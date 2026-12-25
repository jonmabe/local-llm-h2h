#!/usr/bin/env python3
"""Print the result tables as Markdown.

  python3 report.py                      all setups
  python3 report.py SETUP [SETUP ...]    only these folders of results/
  python3 report.py --write              write all tables to RESULTS.md
  python3 report.py --check              check the result files, for CI
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = [("prose_lighthouse", "Prose · lighthouse stories"), ("code_lru", "Code · Python LRU cache"),
        ("code_sqlite", "Code · Python SQLite repository"), ("writing_speed", "Everyday writing · 600-word essays"),
        ("fact_check", "Fact-check")]
TESTS = [("vendor_log_no_thinking", "Vendor log, no thinking"), ("vendor_log_thinking", "Vendor log, thinking"),
         ("email_sorting", "Email sorting"), ("long_document", "Long document"), ("exact_instructions", "Exact instructions"),
         ("math_thinking", "Math, thinking")]
REQUIRED = ["name", "hardware", "model", "quantization", "engine", "command", "notes"]


def load(d):
    get = lambda f: json.loads((d / f).read_text()) if (d / f).exists() else {}
    s = get("setup.json")
    s.update(slug=d.name, h2h=get("h2h.json").get("results", {}), quality=get("quality.json").get("ok", {}), conc=get("concurrency.json") or s.get("reported_streams", {}))
    s["conc"] = {n: v if isinstance(v, dict) else {"combined": v} for n, v in s["conc"].items()}   # old files hold only the total
    return s


def fmt(v, bold=False):
    if v is None:
        return "–"
    t = f"{v:,.1f} tok/s" if isinstance(v, float) else f"{v:,} tok/s"
    return f"**{t}**" if bold else t


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|---|" + "---:|" * (len(head) - 1)] + ["| " + " | ".join(r) + " |" for r in rows]) + "\n"


def speed_row(label, vals):
    best = max((v for v in vals if v is not None), default=None)
    return [label] + [fmt(v, v is not None and v == best) for v in vals]


def report(setups):
    out = []
    for s in setups:
        if not s["h2h"]:
            continue
        out.append(f"## {s['model']} on {s['name']}\n")
        out.append(table(["Workload", "Completed runs", "Average decode tok/s", "Fastest request tok/s"],
                         [[n, str(t["n"]), fmt(t["mean"], True), fmt(t["high"])] for k, n in WORK if (t := s["h2h"].get(k, {}).get("tps"))]))
        out.append(f"Setup: {s['quantization']}, {s['engine']}, {s['hardware']}. {s['notes']}\n")
    names = [s["name"] for s in setups]
    out.append("## Speed across all setups\n")
    rows = []
    for k, n in WORK:
        stat = "median" if k == "fact_check" else "mean"
        rows.append(speed_row(n + (" (median)" if stat == "median" else ""),
                              [((s["h2h"].get(k) or {}).get("tps") or {}).get(stat, s.get("reported_tps", {}).get(k)) for s in setups]))
    out.append(table(["Workload"] + names, rows))
    out.append("## Parallel streams\n\nEach cell: combined speed · speed of one stream · slowest first token.\n")
    par = [x for x in setups if x["conc"]]
    def stream(v, best):
        if not v: return "–"
        return " · ".join([fmt(v["combined"], v["combined"] == best)] + ([fmt(v["per_stream"]), f"{v['first_token']:,} ms"] if "per_stream" in v else []))
    rows = []
    for n in ("1", "2", "4", "8", "16"):
        best = max((x["conc"][n]["combined"] for x in par if n in x["conc"]), default=None)
        rows.append([n] + [stream(x["conc"].get(n), best) for x in par])
    out.append(table(["Streams"] + [x["name"] for x in par], rows))
    out.append("## Accuracy across all setups\n")
    cell = lambda s, k: f"{s['h2h'][k]['pass']}/{s['h2h'][k]['total']}" if k in s["h2h"] else s.get("reported_scores", {}).get(k, "–")
    rows = [[n] + [cell(s, k) for s in setups] for k, n in TESTS]
    for k in ("tool calls", "code", "long logs", "50k docs"):
        rows.append([f"Quality · {k}"] + [f"{sum(s['quality'][k])}/{len(s['quality'][k])}" if k in s["quality"] else "–" for s in setups])
    out.append(table(["Test"] + names, rows))
    out.append("A dash means that nobody ran or reported that test. Setups marked \"reported\" used their own prompts, so they are only a rough comparison. Small score differences can be chance: use `quality.py --compare`.\n")
    return "\n".join(out)


def check(dirs):
    bad = []
    for d in dirs:
        try:
            for f in d.glob("*.json"):
                json.loads(f.read_text())
            s = load(d)
            bad += [f"{d.name}: setup.json has no '{k}'" for k in REQUIRED if k not in s]
            h = d / "h2h.json"
            if not (s.get("reported") or s.get("partial") or h.exists()):
                bad.append(f"{d.name}: no h2h.json, and neither 'reported' nor 'partial' is true")
        except ValueError as e:
            bad.append(f"{d.name}: {e}")
    print("\n".join(bad) or f"{len(dirs)} result folders OK")
    return bool(bad)


args = sys.argv[1:]
dirs = sorted(d for d in (ROOT / "results").iterdir() if d.is_dir())
if args == ["--check"]:
    sys.exit(check(dirs))
if args == ["--write"]:
    (ROOT / "RESULTS.md").write_text("# Results\n\n`python3 report.py --write` makes this file. Do not edit it by hand.\n\n" + report([load(d) for d in dirs]))
else:
    print(report([load(ROOT / "results" / a) for a in args] if args else [load(d) for d in dirs]))
