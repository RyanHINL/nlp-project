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
parser.add_argument("--output", type=Path, default=HERE.parent / "Project12-Poster-56x86cm.pdf")
fonts = Path("/System/Library/Fonts/Supplemental")
parser.add_argument("--regular", default=fonts / "Arial.ttf")
parser.add_argument("--bold", default=fonts / "Arial Bold.ttf")
args = parser.parse_args()
for alias, file in (("R", args.regular), ("B", args.bold)):
    pdfmetrics.registerFont(TTFont(alias, str(file)))

# Coordinates below are in half-millimetres from the top-left.
W, H = 1120, 1720
S = 0.5 * mm
ink, muted, teal, coral = "#102F39", "#395966", "#006E63", "#AF422B"
mint, pale, soft, line = "#70DFC2", "#E3F4EF", "#F2F6F7", "#B5CECE"
slate, white = "#506783", "#FFFFFF"
title = "Do Channel and Reply Cues Help Multi-Party Question Answering?"
pdf = Canvas(str(args.output), pagesize=(W*S, H*S), pageCompression=1, invariant=1)
pdf.setTitle(title)
pdf.setAuthor("YU HIN LIANG, Haoang GUO")
pdf.setSubject("AIAA 4051 • Project 12 • GroupMemBench • December 2026")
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


def section(n,y,label):
    text(46,y,n,18,"B",teal)
    rule(79,y-14,79,y+2,teal,1.6)
    text(94,y,label,18,"B",teal)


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


# Masthead
rect(0,0,W,H,white)
rect(0,0,W,218,ink)
rect(0,0,W,9,mint)
text(46,48,"AIAA 4051     /     NATURAL LANGUAGE PROCESSING",17,"B",mint)
text(1074,48,"FINAL PROJECT 12     /     FALL 2026",17,"B",white,"right")
lines(44,106,["Do channel and reply cues help","multi-party question answering?"],51,53,1030,white,"B")
text(46,197,"YU HIN LIANG, Haoang GUO",21,"B",white)
text(1074,197,"GroupMemBench    /    Finance + Technology    /    60,000 messages",18,"R","#D3E9EB","right")

# Main comparison, bars all use the same zero origin.
section("01",260,"HELD-OUT RESULTS     /     337 QUESTIONS")
text(46,306,"BM25 scored highest on the held-out questions",36,"B",width=1030)
text(46,341,"Each method supplied 10 messages. Qwen2.5-7B-Instruct answered and judged in separate calls.",20,"R",muted,width=1030)
text(46,389,"RETRIEVER",16,"B",muted)
text(712,389,"ACCURACY",16,"B",muted,"right")
text(848,389,"CORRECT",16,"B",muted,"right")
text(959,389,"GAINS",16,"B",teal,"right")
text(1073,389,"LOSSES",16,"B",coral,"right")
for pos in (0,10,20,30):
    xx=292+pos*10
    text(xx,389,str(pos)+"%",15,"R",muted,"center")
    rule(xx,400,xx,552,"#DDE9E9",1)
rule(46,401,1074,401)
for i,(name,n,gain,loss,color) in enumerate([
    ("Original BM25",86,"—","—",teal),("Channel BM25",83,"2","5",coral),("Dense E5*",68,"24","42",slate)
]):
    y=438+i*51
    text(46,y,name,22,"B",ink,width=240)
    rect(292,y-17,n*1000/337,18,color)
    text(712,y,f"{100*n/337:.2f}%",24,"B",color,"right")
    text(848,y,f"{n}/337",22,"R",ink,"right")
    text(959,y,gain,22,"B",teal if i else muted,"right")
    text(1073,y,loss,22,"B",coral if i else muted,"right")
rule(46,557,1074,557)
text(46,584,"Gains and losses count verdict changes relative to BM25.  * Dense E5 was evaluated after the main comparison.",17.7,"R",muted,width=1028)
rect(46,607,1028,61,pale)
text(64,645,"Channel weighting gained 1 answer on development. On the held-out set it changed 55 inputs and lost 3 overall.",17.8,"B",teal,width=990)

# Mechanism and matched example.
section("02",712,"CHANNEL WEIGHTING     /     WHY A RULE DISAPPEARED")
text(46,759,"The reply stayed in the top ten. Its parent dropped out.",34,"B",width=1028)
lines(46,798,["The question cited NotificationAgent as a precedent. The rule for classifying flows was in MonitoringAgent.",
              "When a question identified one channel, we moved its messages up 10 places in BM25’s top 50 and kept 10."],19.2,26,1028,muted)
rect(46,850,500,185,soft)
rect(46,850,500,5,teal)
rect(565,850,509,185,"#FCF2ED")
rect(565,850,509,5,coral)
text(65,888,"ORIGINAL BM25     /     CORRECT",17,"B",teal)
text(584,888,"CHANNEL BM25     /     INCORRECT",17,"B",coral)
text(65,925,"Parent at rank 10",27,"B")
text(584,925,"Reply at rank 3",27,"B")
lines(65,959,["Msg_2006 gave the stability check and all","three labels. QA named instrumentation","cleanup, true gap and manual review."],20,26,458)
lines(584,959,["Msg_2391 described a handoff to analytics.","QA repeated the handoff and omitted all","three labels. Msg_2006 was missing."],20,26,468)
text(46,1064,"Technology  /  knowledge_update_34     •     Several ranks changed, so we cannot isolate one message’s effect.",17.7,"R",muted,width=1028)
rule(46,1086,1074,1086)

# Development-only experiment.
section("03",1126,"REPLY CONTEXT     /     90 DEVELOPMENT QUESTIONS ONLY")
text(46,1170,"Adding parent posts traded six gains for six losses",35,"B",width=1028)
lines(46,1206,["We kept the top three BM25 messages, inserted up to two missing direct parents, then filled the ten slots",
              "in BM25 order. This changed 61 inputs. The other 29 received identical verdicts."],20,26,1028,muted)
text(46,1280,"DEVELOPMENT SCORES",17,"B",teal)
text(564,1280,"WHAT CHANGED WITH REPLY CONTEXT",17,"B",teal)
rule(46,1293,500,1293)
rule(564,1293,1074,1293)
for i,(label,score) in enumerate([("Original BM25","30/90"),("Dense E5","26/90"),("Channel BM25","31/90"),("Reply-aware BM25","30/90")]):
    y=1324+33*i
    text(46,y,label,20,"B" if i==3 else "R")
    text(500,y,score,20,"B",ink,"right")
for i,(label,a,b,change,col) in enumerate([
    ("Multi-hop","4/19","6/19","+2",teal),("User-implicit","3/9","4/9","+1",teal),
    ("Abstention","11/12","8/12","−3",coral),("Other three types","12/50","12/50","0",muted)
]):
    y=1324+33*i
    text(564,y,label,20)
    text(830,y,a,20,"R",ink,"right")
    arrow(851,y-7,31,muted)
    text(965,y,b,20,"B",ink,"right")
    text(1074,y,change,21,"B",col,"right")

# The audit uses baseline misses only. Keep the denominator explicit.
rect(0,1457,1120,156,ink)
text(46,1493,"FAILURE ANALYSIS     /     60 BM25 DEVELOPMENT ERRORS",17,"B",mint)
text(46,1539,"38",38,"B",white)
text(112,1538,"had evidence outside the top ten",19.5,"B",white,width=326)
arrow(443,1529,34,mint)
text(497,1539,"19",38,"B",white)
text(554,1538,"inputs changed",19.5,"B",white)
arrow(729,1529,34,mint)
text(785,1539,"0",38,"B",white)
text(820,1538,"new correct answers",19.5,"B",white)
lines(46,1570,["Only 1 of the 38 questions had a top-three reply pointing to a missing post identified in our review.",
              "That reply ranked third. The first two replies had already filled both available slots."],18.3,25,1028,"#E1F2F0")
text(46,1651,"Data and scoring     /     GroupMemBench  •  Local judge with official scoring rules",17.8,"B",ink,width=904)
text(46,1683,"Question-level split over shared chats     /     github.com/RyanHINL/nlp-project",17.8,"R",muted,width=907)
qr(992,1615,84,"https://github.com/RyanHINL/nlp-project/blob/70046a1/evaluation/supplement.md")
pdf.showPage()
pdf.save()
