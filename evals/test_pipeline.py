#!/usr/bin/env python3
"""Check the scripts end to end on made-up data with known answers. No network, no Claude, standard library only.

It makes the demo reviews, tags them with simple text rules that match the planted problems (standing in for
Claude's reading), runs prepare.py, stats.py and build_report.py, and checks that the numbers come out right:
  - DemoPay's biggest star costs are the 3.2.0 crash and money debited without refund
  - dark mode is mentioned the most but costs no stars
  - the crash shows up as a rise in the later weeks
  - RivalPay users switching to DemoPay are counted
  - about half the reviews are content free
  - the HTML report builds and has no em dashes or arrows

Usage:  python evals/test_pipeline.py
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

RULES = [
    (r"refund|debited|deducted|kat gaya|कट गए|atak", "payments.debited-not-credited", "neg", 3, "", ""),
    (r"dark|night mode", "feature.dark-mode", "mixed", 1, "", ""),
    (r"human|customer care|Support chat", "support.unreachable", "neg", 2, "", ""),
    (r"crash|khul hi nahi|closes on startup|बंद हो", "app.not-opening", "neg", 3, "", ""),
    (r"Moved here from RivalPay|RivalPay chhod", "praise.no-fees", "pos", 0, "RivalPay", "from"),
    (r"Switching to DemoPay", "pricing.extra-charges", "neg", 2, "DemoPay", "to"),
    (r"fast|2 seconds|Simple and clean", "praise.fast", "pos", 0, "", ""),
    (r"cashback bahut kam|few paise", "rewards.cashback-lower-than-advertised", "neg", 1, "", ""),
    (r"platform fee|Hidden charges|extra le raha|Convenience fee", "pricing.extra-charges", "neg", 2, "", ""),
    (r"OTP", "login.otp-not-received", "neg", 2, "", ""),
    (r"offers", "praise.offers", "pos", 0, "", ""),
    (r"KYC|केवाईसी", "kyc.stuck", "neg", 3, "", ""),
    (r"not credited|mila nahi", "rewards.cashback-not-credited", "neg", 2, "", ""),
    (r"cashback", "praise.cashback", "pos", 0, "", ""),
]


def run(*args):
    subprocess.run([PY, *args], check=True, stdout=subprocess.DEVNULL)


def tag(work):
    os.makedirs(os.path.join(work, "tags"), exist_ok=True)
    for b in glob.glob(os.path.join(work, "batches", "*.jsonl")):
        out = []
        for line in open(b, encoding="utf-8"):
            r = json.loads(line)
            t = {"id": r["id"], "themes": [], "sentiment": "pos" if r["rating"] >= 4 else "neg",
                 "severity": 0, "competitors": [], "switch": None, "request": None}
            for pat, theme, sent, sev, comp, sw in RULES:
                if re.search(pat, r["text"], re.I):
                    t.update(themes=[theme], sentiment=sent, severity=sev)
                    if comp:
                        t["competitors"] = [comp]
                        t["switch"] = sw
                    if theme == "feature.dark-mode":
                        t["request"] = "dark mode"
                    break
            out.append(json.dumps(t, ensure_ascii=False))
        with open(os.path.join(work, "tags", os.path.basename(b)), "w", encoding="utf-8") as f:
            f.write("\n".join(out) + "\n")


def main():
    fails = []

    def check(ok, msg):
        print(("PASS  " if ok else "FAIL  ") + msg)
        if not ok:
            fails.append(msg)

    with tempfile.TemporaryDirectory() as tmp:
        data, work = os.path.join(tmp, "data"), os.path.join(tmp, "work")
        run(os.path.join(HERE, "make_demo_data.py"), "--out", data)
        run(os.path.join(ROOT, "scripts", "prepare.py"), *sorted(glob.glob(os.path.join(data, "*.csv"))),
            "--out", work, "--sample", "400", "--batch", "400")
        tag(work)
        run(os.path.join(ROOT, "scripts", "stats.py"), "--work", work)
        s = json.load(open(os.path.join(work, "stats.json"), encoding="utf-8"))
        d = s["DemoPay"]
        drag = {t["theme"]: t["rating_drag"] for t in d["themes"]}
        share = {t["theme"]: t["share"] for t in d["themes"]}
        top2 = [t["theme"] for t in sorted(d["themes"], key=lambda t: -t["rating_drag"])[:2]]
        check(set(top2) == {"app.not-opening", "payments.debited-not-credited"},
              f"top 2 star costs are the crash and the refund problem ({top2})")
        check(max(share, key=share.get) in ("feature.dark-mode", "praise.fast"),
              "dark mode is among the most mentioned themes")
        check(drag.get("feature.dark-mode", 1) <= 0, "dark mode costs no stars")
        mv = {m["area"]: m for m in d["moves"]}
        check("app" in mv and mv["app"]["after"] > mv["app"]["before"] + 0.05, "crash reviews rise in the later weeks")
        v = [x for x in d["versions"] if x["version"].endswith("3.2.0")]
        check(bool(v) and max(x["low_share"] for x in v) > 0.25, "version 3.2.0 has a high share of 1-2 star reviews")
        check(s["RivalPay"]["switching"].get("DemoPay (to)", 0) >= 3, "RivalPay users moving to DemoPay are counted")
        f = d["funnel"]
        cf = f["content_free"] / f["reviews"]
        check(0.3 <= cf <= 0.65, f"content-free share is about half ({cf:.0%})")

        html = os.path.join(tmp, "report.html")
        run(os.path.join(ROOT, "scripts", "build_report.py"), "--work", work, "--data", data,
            "--findings", os.path.join(ROOT, "examples", "demo", "findings.json"), "--out", html)
        text = open(html, encoding="utf-8").read()
        check("Comparison and summary" in text and "DemoPay" in text, "HTML report builds with tabs")
        check(not re.search("[—→]", text), "HTML report has no em dashes or arrows")

    print(f"\n{'All checks passed' if not fails else str(len(fails)) + ' check(s) failed'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
