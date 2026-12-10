"""E5 baseline for the fixed GroupMemBench development or evaluation split."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import tempfile
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np

from retrieval.data_tools import DATA, DOMAINS, ROOT, UP, messages, questions, retrieval_input

MODEL = "intfloat/e5-small-v2"
REVISION = "ffb93f3bd4047442299a41ebb6fa998a38507c52"
MODEL_SHA256 = "4b8205be2a3c5fc53c6534d76a2012064f7309c162b806f2889c6ec8ec4fdcba"
CUDA_MODEL_SHA256 = "45bfa60070649aae2244fbc9d508537779b93b6f353c17b0f95ceccb1c5116c1"
CONFIG_GIT_BLOB = "c5aba64a4d8f4c631ef0beddc89704232d2e649d"
TOKENIZER_GIT_BLOB = "688882a79f44442ddc1f60d70334a7ff5df0fb47"
METHODS = {"cpu": "dense_e5_small_v2_onnx", "cuda": "dense_e5_small_v2_cuda_fp32"}
DIMENSIONS = 384
MAX_TOKENS = 512
TOP_K = 10
MANIFEST_SHA256 = "8bbae5e00e98e6f8972e8ac6b1a1c23d03d9219ca72e0f62c459208e4daf1d72"


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_git_blob(body: bytes, expected: str, label: str) -> None:
    if hashlib.sha1(f"blob {len(body)}\0".encode() + body).hexdigest() != expected:
        raise ValueError(f"{label} differs from the pinned model revision")


class Encoder:
    def __init__(self, directory: Path, batch_size: int, threads: int, device: str = "cpu"):
        from tokenizers import Tokenizer

        tokenizer_path = directory / "tokenizer.json"
        body = tokenizer_path.read_bytes()
        verify_git_blob(body, TOKENIZER_GIT_BLOB, "Tokenizer")
        self.tokenizer_sha256 = hashlib.sha256(body).hexdigest()
        self.tokenizer = Tokenizer.from_file(str(tokenizer_path))
        pad = self.tokenizer.token_to_id("[PAD]")
        if pad is None:
            raise ValueError("Expected the E5 BERT padding token")
        self.tokenizer.enable_padding(pad_id=pad)
        self.tokenizer.enable_truncation(max_length=MAX_TOKENS)
        self.batch_size = batch_size
        self.device = device

        if device == "cuda":
            import torch
            from transformers import AutoModel

            if not torch.cuda.is_available():
                raise RuntimeError("CUDA was requested but PyTorch cannot use the GPU")
            self.model_sha256 = sha256(directory / "model.safetensors")
            if self.model_sha256 != CUDA_MODEL_SHA256:
                raise ValueError("Safetensors weights differ from the pinned model revision")
            verify_git_blob((directory / "config.json").read_bytes(), CONFIG_GIT_BLOB, "Config")
            torch.set_num_threads(threads)
            torch.backends.cuda.matmul.allow_tf32 = False
            torch.backends.cudnn.allow_tf32 = False
            self.torch = torch
            self.model = AutoModel.from_pretrained(
                directory, local_files_only=True, use_safetensors=True,
                trust_remote_code=False, torch_dtype=torch.float32,
            ).eval().to("cuda")
            self.runtime = {"torch": torch.__version__, "transformers": version("transformers"),
                            "cuda": torch.version.cuda, "gpu": torch.cuda.get_device_name()}
        else:
            import onnxruntime as ort

            model_path = directory / "model.onnx"
            self.model_sha256 = sha256(model_path)
            if self.model_sha256 != MODEL_SHA256:
                raise ValueError("ONNX weights differ from the pinned model revision")
            options = ort.SessionOptions()
            options.intra_op_num_threads = threads
            self.session = ort.InferenceSession(str(model_path), sess_options=options,
                                                providers=["CPUExecutionProvider"])
            self.inputs = {item.name for item in self.session.get_inputs()}
            self.runtime = {"onnxruntime": ort.__version__}

    def pool(self, feed: dict[str, np.ndarray]) -> np.ndarray:
        if self.device == "cuda":
            torch = self.torch
            with torch.inference_mode():
                inputs = {name: torch.from_numpy(array).to("cuda") for name, array in feed.items()}
                hidden = self.model(**inputs).last_hidden_state
                mask = inputs["attention_mask"]
                pooled = (hidden * mask.unsqueeze(-1)).sum(dim=1) / mask.sum(dim=1, keepdim=True)
                return pooled.cpu().numpy()

        hidden = self.session.run(["last_hidden_state"], {name: feed[name] for name in self.inputs})[0]
        mask = feed["attention_mask"]
        pooled = (hidden * mask[..., None].astype(np.float32)).sum(axis=1)
        pooled /= mask.sum(axis=1, keepdims=True)
        return pooled

    def encode(self, texts: list[str], prefix: str, log_label: str = "") -> np.ndarray:
        result = np.empty((len(texts), DIMENSIONS), dtype=np.float32)
        # Group similar lengths to spend less time on padding; restore corpus order.
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        for offset in range(0, len(order), self.batch_size):
            indices = order[offset:offset + self.batch_size]
            batch = self.tokenizer.encode_batch([prefix + texts[i] for i in indices])
            mask = np.asarray([e.attention_mask for e in batch], dtype=np.int64)
            feed = {"input_ids": np.asarray([e.ids for e in batch], dtype=np.int64),
                    "attention_mask": mask,
                    "token_type_ids": np.asarray([e.type_ids for e in batch], dtype=np.int64)}
            pooled = self.pool(feed)
            norm = np.linalg.norm(pooled, axis=1, keepdims=True)
            if not np.isfinite(norm).all() or np.any(norm <= 0):
                raise ValueError("Non-finite or empty embedding")
            result[indices] = pooled / norm
            done = offset + len(indices)
            if log_label and (offset % (self.batch_size * 50) == 0 or done == len(texts)):
                print(f"{log_label}: {done}/{len(texts)}", flush=True)
        return result


def index(encoder: Encoder, domain: str, records: list[dict], cache: Path,
          corpus_digest: str, settings: dict) -> tuple[np.ndarray, bool]:
    # Bind cache entries to the model, inference settings, source data and row ordering.
    key = hashlib.sha256(json.dumps(
        [settings, corpus_digest, [m["msg_node"] for m in records]], sort_keys=True
    ).encode()).hexdigest()
    path = cache / f"{domain}-{key}.npy"
    if path.exists():
        values = np.load(path, allow_pickle=False)
        if values.shape != (len(records), DIMENSIONS) or values.dtype != np.float32:
            raise ValueError(f"Invalid index cache: {path}")
        return values, True
    values = encoder.encode([UP["message_index_text"](m) for m in records], "passage: ", domain)
    with tempfile.NamedTemporaryFile(dir=cache, suffix=".npy", delete=False) as f:
        tmp = Path(f.name)
        try:
            np.save(f, values, allow_pickle=False)
            f.flush()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    return values, False


def split_uids(path: Path, split: str) -> list[str]:
    # Pin membership and order in both splits, including swaps that preserve their sizes.
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("Expected the frozen 90-development / 337-evaluation manifest")
    return json.loads(raw)[split]


def run(args: argparse.Namespace) -> None:
    receipt = args.output.with_suffix(".receipt.json")
    if args.output.exists() or receipt.exists():
        raise FileExistsError("Choose a new output path")
    split = getattr(args, "split", "development")
    uids = split_uids(args.manifest, split)
    wanted = set(uids)
    cases = {q["uid"]: q for domain in DOMAINS for q in questions(domain) if q["uid"] in wanted}
    if set(cases) != wanted:
        raise ValueError(f"{split} manifest differs from the source questions")
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    encoder = Encoder(args.model_dir, args.batch_size, args.threads, args.device)
    method = METHODS[args.device]
    sources = ROOT / "configs/data_sources.json"
    expected = json.loads(sources.read_text())["files"]
    for path, digest in expected.items():
        if sha256(DATA / path) != digest:
            raise ValueError(f"Dataset checksum mismatch: {path}")
    settings = {
        "embedding_model": MODEL, "embedding_revision": REVISION, "tokenizer_revision": REVISION,
        "model_sha256": encoder.model_sha256, "tokenizer_sha256": encoder.tokenizer_sha256,
        "device": args.device, "runtime": encoder.runtime,
        "dimensions": DIMENSIONS, "max_tokens": MAX_TOKENS, "top_k": TOP_K,
        "pooling": "masked_mean_l2", "ranking": "cosine_desc_stable_source_order",
        "query_prefix": "query: ", "passage_prefix": "passage: ",
        "batch_size": args.batch_size, "threads": args.threads,
        "numpy": np.__version__, "tokenizers": version("tokenizers"),
        "platform": platform.platform(),
    }
    retrieved_by_uid = {}
    metrics = {}
    for domain in DOMAINS:
        start = time.perf_counter()
        records = messages(domain)
        source_path = f"data/final/{domain}/synthetic_domain_channels_rolevariants_{domain}.json"
        vectors, cached = index(encoder, domain, records, args.cache, expected[source_path], settings)
        domain_uids = [uid for uid in uids if cases[uid]["domain"] == domain]
        metrics[domain] = {
            "messages": len(records), "queries": len(domain_uids), "cache_hit": cached,
            "index_seconds": round(time.perf_counter() - start, 3),
        }
        for uid in domain_uids:
            q = cases[uid]
            query = retrieval_input(q)
            search = " ".join(filter(None, (query["asking_user_id"], query["question"])))
            start = time.perf_counter()
            vector = encoder.encode([search], "query: ")[0]
            scores = vectors @ vector
            top = np.argsort(-scores, kind="stable")[:TOP_K]
            hits = []
            for rank, idx in enumerate(top, start=1):
                msg = records[idx]
                hits.append(dict(rank=rank, msg_node=msg["msg_node"], channel=msg["_channel"],
                                 speaker=msg["author"], score=float(scores[idx]),
                                 formatted_passage=UP["format_retrieved_message"](msg)))
            retrieved_by_uid[uid] = dict(
                uid=uid, domain=domain, qtype=q["qtype"], split=split, method=method,
                question=q["question"], asking_user_id=q.get("asking_user_id"), retrieved=hits,
                retrieval_seconds=time.perf_counter()-start, qa_status="not_run",
            )
    with args.output.open("x", encoding="utf-8") as output:
        for uid in uids:
            output.write(json.dumps(retrieved_by_uid[uid], ensure_ascii=False, allow_nan=False) + "\n")
    with receipt.open("x", encoding="utf-8") as output:
        json.dump(dict(method=method, split=split, rows=len(uids),
                       command=["python", "-m", "retrieval.dense_retrieve", *sys.argv[1:]],
                       output_sha256=sha256(args.output), manifest_sha256=MANIFEST_SHA256,
                       data_sources_sha256=sha256(sources), settings=settings, metrics=metrics),
                  output, indent=2)
        output.write("\n")
    print(f"Wrote {len(uids)} rows to {args.output} and receipt to {receipt}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=ROOT / "configs/manifest.json")
    parser.add_argument("--split", choices=("development", "evaluation"), default="development")
    parser.add_argument("--cache", type=Path, default=Path("cache/dense-e5"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--threads", type=int, default=6)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    if args.batch_size < 1 or args.threads < 1:
        parser.error("--batch-size and --threads must be positive")
    run(args)


if __name__ == "__main__":
    main()
