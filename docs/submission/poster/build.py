"""Rebuild the 560 x 860 mm vector poster with ReportLab. See ../README.md."""
import argparse
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.graphics.barcode import qrencoder

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, default=HERE.parent / "Group17-Project12-Poster.pdf")
fonts = Path("/System/Library/Fonts/Supplemental")
parser.add_argument("--regular", default=fonts / "Arial.ttf")
parser.add_argument("--bold", default=fonts / "Arial Bold.ttf")
parser.add_argument("--display", default=fonts / "Georgia Bold.ttf")
args = parser.parse_args()
pdfmetrics.registerFont(TTFont("D", str(args.display)))
for alias, file in (("R", args.regular), ("B", args.bold)):
    pdfmetrics.registerFont(TTFont(alias, str(file)))

# Coordinates below are in half-millimetres from the top-left.
W, H = 1120, 1720
S = 0.5 * mm
ink, muted, teal, coral = "#102942", "#40596C", "#006B61", "#B03824"
mint, pale, soft, line = "#75E4CB", "#E0F4EF", "#F1F5F7", "#B8CAD1"
slate, white, gold = "#435D99", "#FFFFFF", "#FFCF72"
blush, fog, dim = "#FBEAE5", "#D4E4EF", "#92B0C3"
title = "Do Channel and Reply Cues Help Multi-Party Question Answering?"
pdf = Canvas(str(args.output), pagesize=(W*S, H*S), pageCompression=1, invariant=1, initialFontName="R")
pdf.setTitle("Group 17 | Project 12 | " + title)
pdf.setAuthor("YU HIN LIANG, Haoang GUO")
pdf.setSubject("AIAA 4051 • Group 17 • Project 12 • GroupMemBench • December 2026")
pdf.setCreator("Project 12 / ReportLab")
pdf.scale(S,S)


def rect(x,y,w,h,fill):
    pdf.setFillColor(HexColor(fill))
    pdf.rect(x,H-y-h,w,h,stroke=0,fill=1)


def rule(x,y,x2,y2,color=line,weight=1):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(weight)
    pdf.line(x,H-y,x2,H-y2)


def text(x,y,s,size=19,font="R",color=ink,align="left",width=None):
    n = pdfmetrics.stringWidth(s,font,size)
    if width is not None and n > width + .1:
        raise ValueError(f"{s!r} needs {n:.1f}, available {width}")
    x -= {"left":0,"right":n,"center":n/2}[align]
    if x<0 or x+n>W or not size*.6<y<H:
        raise ValueError(f"Off-page text: {s}")
    pdf.setFillColor(HexColor(color))
    pdf.setFont(font,size)
    pdf.drawString(x,H-y,s)


def lines(x,y,strings,size,leading,width,color=ink,font="R"):
    for i,s in enumerate(strings):
        text(x,y+i*leading,s,size,font,color,width=width)


def arrow(x,y,length,color):
    rule(x,y,x+length,y,color,2.5)
    rule(x+length-9,y-7,x+length,y,color,2.5)
    rule(x+length-9,y+7,x+length,y,color,2.5)


def qr(x,y,side,url):
    code = qrencoder.QRCode(None,qrencoder.QRErrorCorrectLevel.M)
    code.addData(url)
    code.make()
    n = code.getModuleCount()
    cell = side/(n+8)
    rect(x,y,side,side,white)
    for i in range(n):
        for j in range(n):
            if code.isDark(i,j):
                rect(x+(4+j)*cell,y+(4+i)*cell,cell+.012,cell+.012,"#031920")
    pdf.linkURL(url,(x,H-y-side,x+side,H-y),relative=1,thickness=0)


def dot(x, y, r, color):
    pdf.setFillColor(HexColor(color))
    pdf.circle(x, H-y, r, stroke=0, fill=1)


def sweep(x1, y1, x2, y2, color, weight=1.5):
    """Cubic rank trace with horizontal tangents at both endpoints."""
    d = (x2 - x1) * .48
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(weight)
    pdf.bezier(x1, H-y1, x1+d, H-y1, x2-d, H-y2, x2, H-y2)


def head(x, y, label, size=15, color=teal):
    text(x, y, label, size, "B", color)


def heading(n, y, label):
    text(40, y-1, n, 23, "B", teal)
    rule(83, y-21, 83, y+2, teal, 2)
    text(99, y, label, 27, "D", ink, width=986)


def plus_minus(x, y, positive):
    c = teal if positive else coral
    dot(x, y, 13, c)
    rule(x-7, y, x+7, y, white, 2.7)
    if positive:
        rule(x, y-7, x, y+7, white, 2.7)


def speech(x, y, w, color, reverse=False):
    """Discussion thread symbol used in the masthead."""
    pdf.setFillColor(HexColor(color))
    pdf.roundRect(x, H-y-34, w, 34, 9, stroke=0, fill=1)
    a = x+w-15 if reverse else x+15
    d = -10 if reverse else 10
    p = pdf.beginPath()
    p.moveTo(a, H-y-32)
    p.lineTo(a, H-y-42)
    p.lineTo(a+d, H-y-32)
    p.close()
    pdf.drawPath(p, fill=1, stroke=0)
    for i, f in enumerate([1, .65]):
        rule(x+12, y+12+9*i, x+12+(w-24)*f, y+12+9*i, ink, 3)


# The masthead uses a thread diagram rather than a stock illustration.
rect(0, 0, W, H, white)
rect(0, 0, W, 174, ink)
head(40, 30, "HKUST(GZ)     /     AIAA 4051     NATURAL LANGUAGE PROCESSING", 15, mint)
text(1080, 30, "GROUP 17     /     PROJECT 12     /     GROUPMEMBENCH", 15, "B", white, "right")
lines(38, 83, ["Do channel and reply cues help", "multi-party question answering?"],
      45, 47, 880, white, "D")
head(40, 159, "YU HIN LIANG    ·    Haoang GUO", 17, mint)
rule(927, 69, 927, 126, dim, 2.5)
rule(927, 126, 1005, 126, dim, 2.5)
rule(927, 69, 945, 69, dim, 2.5)
dot(927, 69, 5, mint)
dot(927, 126, 5, gold)
speech(942, 52, 98, mint)
speech(980, 106, 97, gold, True)

# Retrieval is the only moving part. Reference answers enter only at judging.
heading("01", 215, "Four ways to choose ten messages")
text(1080, 214, "90 development   /   337 held out", 17, "B", teal, "right")
text(40, 243, "We used 60,000 Finance and Technology messages. Development and held-out questions share the same conversations.",
     17.2, "R", muted, width=1040)
x0, x1 = 211, 703
for i, (name, desc, fg, fill) in enumerate([
        ("BM25", "Rank messages by lexical match.", ink, soft),
        ("Channel", "Unique channel hint? Lift its hits 10 ranks in the top 50.", teal, pale),
        ("Dense E5", "Rank by cosine similarity with e5-small-v2.", slate, "#EBEFF9"),
        ("Reply", "Insert up to 2 parents of BM25’s top 3. Dev only.", coral, blush)]):
    y = 277 + 33*i
    rect(x0, y-15, x1-x0, 30, fill)
    rect(x0, y-15, 4, 30, fg)
    head(x0+13, y+5, name, 16, fg)
    text(x0+106, y+5, desc, 15.4, "R", ink, width=x1-x0-110)
    sweep(157, 326, 202, y, "#7097A2", 1.9)
    dot(202, y, 3, teal)
    sweep(x1+9, y, 754, 326, "#7097A2", 1.9)
    dot(x1+9, y, 3, teal)
head(40, 294, "QUERY", 14.5)
head(40, 325, "Question", 20, ink)
text(40, 349, "+ asker ID", 18, "R", muted)
dot(157, 326, 4, teal)
arrow(753, 326, 25, teal)
rect(789, 266, 123, 119, soft)
rect(949, 266, 131, 119, ink)
arrow(916, 326, 28, teal)
for x, title_, desc, label, c1, c2 in [
        (850.5, "QA", ["Top 10 posts", "+ query"], "Answer", ink, teal),
        (1014.5, "JUDGE", ["Answer, gold", "+ question"], "Verdict", white, mint)]:
    text(x, 290, title_, 16, "B", c2, "center")
    for j, s in enumerate(desc):
        text(x, 317+j*19, s, 16, "R", c1, "center")
    rule(x-46, 347, x+46, 347, "#8AABB7", .9)
    text(x, 373, label, 17.5, "B", c1, "center")
text(40, 418, "We ran Qwen2.5-7B-Instruct locally in separate QA and judge calls. Only an exact “correct” after normalization earned credit.",
     16.7, "R", muted, width=1040)
rule(40, 434, 1080, 434, ink, 1.7)

# Each colored symbol below is a single paired verdict change, not a rescaled bar.
heading("02", 474, "Channel weighting cost three answers on the held-out set")
head(40, 508, "CORRECT ANSWERS BY QUESTION TYPE", 15.5)
text(535, 508, "337 questions", 15.5, "B", muted, "right")
rect(40, 521, 495, 29, ink)
text(50, 541, "Question type", 15.5, "B", white)
columns = [233, 321, 418, 521]
for x, label in zip(columns, ["N", "BM25", "Channel", "Dense E5"]):
    text(x, 541, label, 15.5, "B", white, "right")
groups = [
    ("Multi-hop", 70, 19, 20, 15), ("Knowledge update", 53, 11, 10, 6),
    ("Temporal", 65, 9, 9, 7), ("User-implicit", 34, 17, 16, 12),
    ("Term ambiguity", 70, 2, 1, 1), ("Abstention", 45, 28, 27, 27)]
totals = [sum(g[k] for g in groups) for k in range(1, 5)]
assert totals == [337, 86, 83, 68]
for i, (name, n, a, b, d) in enumerate(groups):
    y = 571+26*i
    if i % 2 == 0:
        rect(40, y-19.5, 495, 26, soft)
    text(50, y, name, 16.4, "R", ink)
    for j, (x, value) in enumerate(zip(columns, (n, a, b, d))):
        if j >= 1:
            # A common 0–100% scale in each cell. The number is a count.
            rect(x-71, y-11, 62*value/n, 9, ("", "#A3BCC9", "#72C8B2", "#ABBAE2")[j])
        text(x, y, str(value), 16.4, "B" if j else "R", ink if j else muted, "right")
rect(40, 707, 495, 31, pale)
head(50, 729, "Overall", 18, ink)
for x, n in zip(columns, totals):
    text(x, 729, str(n), 20, "B", ink, "right")
text(50, 762, "% judged correct", 16.5, "B", ink)
for x, value in zip(columns[1:], totals[1:]):
    text(x, 762, f"{value/337:.2%}", 18.8, "B", ink, "right")
rule(40, 773, 535, 773)
text(40, 796, "Bars show the share correct. Dense E5 was a follow-up.", 15.8, "R", muted, width=495)

rule(560, 495, 560, 795, line)
head(585, 508, "CHANNEL VS. BM25    /    PAIRED VERDICTS", 15.5)
rect(585, 521, 495, 108, soft)
for i in range(2):
    plus_minus(628+34*i, 556, True)
for i in range(5):
    plus_minus(726+34*i, 556, False)
text(645, 604, "2 gains", 20, "B", teal, "center")
text(794, 604, "5 losses", 20, "B", coral, "center")
rule(899, 539, 899, 610, line, 1.5)
text(989, 574, "−3", 50, "B", coral, "center")
text(989, 607, "−0.89 pp", 19, "B", coral, "center")
head(585, 660, "330 verdicts stayed the same", 20, ink)
text(585, 684, "Both methods got 81 right and 249 wrong.", 17.8, "R", muted)
rule(585, 700, 1080, 700)
lines(585, 725, ["Channel changed 55 inputs. In 53, new posts entered.",
                 "In 2, only the order changed. Both gains involved dates.",
                 "Finance broke even. Technology lost three answers."],
      17.1, 23.5, 495, ink)
text(585, 797, "Dense E5 gained 24 and lost 42 against BM25.", 16, "B", slate, width=495)

# Two complete, ordered Technology contexts. Outside endpoints have no rank.
rule(40, 815, 1080, 815, ink, 1.7)
heading("03", 855, "The reply stayed in the top ten. Its parent dropped out.")
lines(40, 885, ["How should the team classify flows in the monitoring matrix? The question named NotificationAgent as a precedent.",
                "That name triggered the boost, but the full rule appeared in MonitoringAgent."], 17.6, 23, 1040, muted)

left = [6725, 2391, 28517, 1240, 1715, 8660, 6835, 15235, 26031, 2006]
right = [6725, 26031, 2391, 28517, 9412, 1240, 6227, 1715, 8660, 6835]
assert len(set(left) & set(right)) == 8
xl, xr = 175, 400
reply, parent = 2391, 2006
reply_fill = "#E8EFFB"
trace = "#98AEBF"


def row(i):
    return 971 + 21.7*i


def post_style(post):
    if post == reply:
        return slate, reply_fill
    if post == parent:
        return coral, blush
    if post not in left:
        return teal, pale
    return ink, None


# Keep rank, ID and the two focus paths distinct even in a grayscale print.
rect(40, 925, 495, 29, soft)
head(49, 945, "BM25", 15.4, ink)
text(287.5, 945, "MESSAGE ID", 13.8, "B", muted, "center")
text(526, 945, "CHANNEL", 15.4, "B", ink, "right")
for idx, order, pos, align in [(0, left, xl, "right"), (1, right, xr, "left")]:
    for i, post in enumerate(order):
        y = row(i)
        color, fill = post_style(post)
        if fill:
            rect(40 if not idx else xr+7, y-10, 128, 20, fill)
        text(64 if not idx else 511, y+5, f"{i+1:02}", 14.2, "B", muted, "center")
        text(pos-13 if not idx else pos+13, y+5.4,
             str(post) if post in left else f"+ {post}",
             16, "B" if fill else "R", color, align)
        dot(pos, y, 4.2 if fill else 3.1, color if fill else trace)
for x in (87, 488):
    rule(x, 961, x, 1176, line, .9)

outside = 1205
for post in left:
    if post in (reply, parent):
        continue
    y0 = row(left.index(post))
    if post in right:
        sweep(xl, y0, xr, row(right.index(post)), trace, 1.65)
    else:
        sweep(xl, y0, 300, outside, trace, 1.65)
        dot(300, outside, 3.1, trace)
pdf.setDash(6, 4)
rule(40, 1185, 535, 1185, "#728B9F", 1.4)
pdf.setDash()
for post, x in [(9412, 210), (6227, 233)]:
    sweep(x, outside, xr, row(right.index(post)), teal, 2)
    dot(x, outside, 3.4, teal)

# Give the two linked messages a white keyline where paths cross.
for post, color in [(reply, slate), (parent, coral)]:
    start = row(left.index(post))
    end = row(right.index(post)) if post in right else outside
    sweep(xl, start, xr, end, white, 7.6)
    sweep(xl, start, xr, end, color, 4.3)
    dot(xl, start, 4.6, color)
    dot(xr, end, 4.6, color)
head(48, 1210, "OUTSIDE TOP 10", 14, muted)
head(413, 1210, "2006", 16, coral)

# Match the rank summaries to the thread colors on the right.
rect(40, 1225, 242, 35, reply_fill)
rect(293, 1225, 242, 35, blush)
head(93, 1249, "Reply   2", 18, slate)
arrow(178, 1243, 29, slate)
head(218, 1249, "3", 18, slate)
head(323, 1249, "Parent   10", 18, coral)
arrow(428, 1243, 29, coral)
head(468, 1249, "OUT", 18, coral)

rule(560, 925, 560, 1260, line)
# Read the parent and reply vertically in chronological order.
rule(592, 939, 592, 1040, line, 2.4)
dot(592, 939, 6.8, coral)
dot(592, 1040, 6.8, slate)
head(612, 945, "PARENT    /    Msg_2006    ·    User_1    ·    21 JUL", 15.5, coral)
lines(612, 970, ["First check that outcomes and correlation IDs are",
                 "stable. Then label each flow as instrumentation",
                 "cleanup, a true gap or a case for manual review."],
      17.1, 21.5, 468, ink)
head(612, 1046, "DIRECT REPLY    /    Msg_2391    ·    User_18    ·    22 JUL", 15.3, slate)
lines(612, 1071, ["“… then let analytics classify the rest after QA",
                  "confirms the blocker behavior.”"], 17.1, 21.5, 468, ink)
rule(585, 1108, 1080, 1108, line)
head(585, 1133, "BM25    /    CORRECT", 15.5, teal)
text(585, 1157, "The answer gave the stability test and all three labels.", 17.1, "R", ink, width=495)
head(585, 1186, "CHANNEL    /    INCORRECT", 15.5, coral)
lines(585, 1210, ["The answer echoed the handoff to analytics and",
                  "left out all three labels."], 17.1, 21, 495, ink)
text(585, 1256, "Technology   /   knowledge_update_34   /   held out", 14.6, "B", muted)
text(40, 1286, "Eight posts stayed, two entered and two left. Several ranks changed, so we cannot isolate the effect of removing the parent.",
     16.1, "R", muted, width=1040)
rule(40, 1302, 1080, 1302, ink, 1.7)

# The development-only experiment and the overlapping failure labels
# have different denominators. Keep the audit on its own side of the page.
heading("04", 1341, "Why did adding parent posts break even on development?")
head(40, 1376, "60 BM25 ERRORS    /    SELECTED AUDIT LABELS", 15.5)
head(585, 1376, "90 DEVELOPMENT QUESTIONS    /    CORRECT ANSWERS", 15.5)
rule(560, 1361, 560, 1616, line)
for i, (label, n) in enumerate([
        ("Evidence outside the top ten", 38), ("Time, update or reply links", 17),
        ("QA missed an available detail", 15), ("Ambiguous references or rules", 14),
        ("Wrong speaker, group or task", 11), ("Possible judge error", 6)]):
    y = 1406+27*i
    text(40, y, label, 16.9, "B" if not i else "R", ink, width=265)
    rect(307, y-12, 190, 12, "#E5EEF1")
    rect(307, y-12, 190*n/60, 12, teal if not i else "#638599")
    text(534, y, str(n), 17.5, "B", teal if not i else ink, "right")
lines(40, 1575, ["The AI-assisted review allowed multiple labels per error.",
                 "GroupMemBench provides no gold evidence IDs."],
      16.4, 22, 496, muted)
for i, (name, n) in enumerate([("BM25", 30), ("Channel", 31), ("Dense E5", 26), ("Reply", 30)]):
    x = 585+125*i
    rect(x, 1389, 120, 61, pale if i == 3 else soft)
    text(x+60, 1410, name, 15.5, "B", teal if i == 3 else muted, "center")
    text(x+60, 1438, str(n)+"/90", 22, "B", ink, "center")
lines(585, 1478, ["Reply changed 61 inputs. Six gains offset six losses.",
                  "It gained two multi-hop and one user-implicit answer",
                  "but lost three correct abstentions."], 16.8, 21.5, 495, ink)
rule(585, 1537, 1080, 1537)
head(585, 1565, "Missing evidence   /   19 inputs changed, 0 gains", 18, teal)
lines(585, 1589, ["Only 1 of 38 cases had a top-three link to a cited post.",
                  "The first two hits filled both slots before that link."],
      16.4, 21.5, 495, ink)

# Short take-home conclusion, plus a link to the paired evidence.
rect(0, 1627, W, 93, ink)
head(40, 1661, "TAKEAWAY", 15.6, mint)
text(155, 1662, "A channel name can point to the wrong thread. A reply can omit the rule.", 20.3, "B", white, width=824)
text(40, 1696, "GroupMemBench   /   Local judge with official scoring rules     •     github.com/RyanHINL/nlp-project", 16.1, "R", fog, width=924)
qr(1005, 1636, 69, "https://github.com/RyanHINL/nlp-project/blob/70046a1/evaluation/supplement.md")
pdf.showPage()
pdf.save()
