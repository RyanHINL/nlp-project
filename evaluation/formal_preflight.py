"""Measure the real formal requests with the frozen local tokenizer, without inference."""
import argparse
import hashlib
import json
from pathlib import Path

from evaluation import contract, formal, local_model, preflight


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("qa", "judge"))
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--qa", type=Path, help="Complete QA artifact for the judge profile")
    parser.add_argument("--output", type=Path, required=True, help="New profile JSON")
    parser.add_argument("--tokenizer-dir", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, default=contract.DATA)
    parser.set_defaults(scope=formal.SCOPE)
    args = parser.parse_args(argv)
    if bool(args.qa) != (args.stage == "judge"):
        parser.error("--qa is required only for judge")
    try:
        from transformers import AutoTokenizer
        cfg = local_model.load_config(args.config)
        stage = cfg[args.stage]
        tokenizer = AutoTokenizer.from_pretrained(
            str(args.tokenizer_dir.resolve()), local_files_only=True, trust_remote_code=False)
        template_hash = hashlib.sha256(tokenizer.get_chat_template().encode()).hexdigest()
        if template_hash != stage["chat_template_sha256"]:
            raise ValueError("Tokenizer template differs from the frozen configuration")
        # plan() performs the same validation and constructs the exact requests used in production.
        plan = formal.plan(args)
        cases, counts, over_budget = [], [], []
        for row in plan:
            entry = row[args.stage]
            case = {"uid": row["uid"], "status_before_calls": entry["status"]}
            if entry["status"] != "skipped_qa":
                messages = entry["request"]["messages"]
                n = len(tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                      return_dict=False))
                case.update(prompt_tokens=n, messages_sha256=contract.digest_json(messages))
                counts.append(n)
                if n + stage["max_tokens"] > cfg["context_tokens"]:
                    over_budget.append(row["uid"])
            cases.append(case)
        profile = dict(stage=args.stage, split="evaluation", method=plan[0]["method"], planned=len(plan),
                       input_sha256=contract.sha256_file(args.input),
                       config_sha256=contract.sha256_file(args.config),
                       manifest_sha256=contract.sha256_file(contract.MANIFEST),
                       tokenizer_revision=stage["tokenizer_revision"], chat_template_sha256=template_hash,
                       context_tokens=cfg["context_tokens"], reserve=stage["max_tokens"],
                       prompt_tokens=preflight.distribution(counts) if counts else None,
                       over_budget_uids=over_budget, cases=cases)
        if args.qa:
            profile["source_qa_sha256"] = contract.sha256_file(args.qa)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(profile, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
        print(json.dumps({k: v for k, v in profile.items() if k in
                          ("stage", "method", "planned", "prompt_tokens", "over_budget_uids")}))
    except (ValueError, OSError, KeyError, ImportError) as exc:
        parser.exit(2, f"profile failed: {exc}\n")


if __name__ == "__main__":
    main()
