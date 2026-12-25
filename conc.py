"""Speed with 1 to 16 parallel streams: two warm prose batches for each level.

  python3 conc.py BASE MODEL OUT [effort|template] [--max N]

combined:    all completion tokens / time from the start of the batch to its last token (mean of the batches)
per_stream:  median decode speed of one stream
first_token: slowest time to the first token, in ms
The server must permit N parallel requests. If not, requests wait and first_token becomes large.
"""
import json, statistics, sys, time, types
from concurrent.futures import ThreadPoolExecutor
import h2h

args = sys.argv[1:]
top = 16
if "--max" in args:
    i = args.index("--max"); top = int(args[i + 1]); del args[i:i + 2]
c = h2h.Client(types.SimpleNamespace(base=args[0], model=args[1], think_style=(args[3:] or ["effort"])[0]))
things = ["rivers", "clocks", "bridges", "tea", "maps", "wool", "glass", "salt", "kites", "caves", "ships", "bees", "paper", "ice", "drums", "gardens"]
out = {}
for n in (1, 2, 4, 8, 16):
    if n > top:
        break
    c.ask("Say hello.", max_tokens=20)
    combined, runs = [], []
    for batch in range(2):
        t = time.perf_counter()
        with ThreadPoolExecutor(n) as ex:
            r = list(ex.map(lambda k: c.ask(f"Run {n}-{batch}. Write a 600-word essay about the history of {things[k]}.", False, 800, 0.7), range(n)))
        combined.append(sum(x["tokens"] for x in r) / (time.perf_counter() - t)); runs += r
    out[n] = {"combined": round(statistics.mean(combined), 1), "per_stream": round(statistics.median(x["tps"] for x in runs if x["tps"]), 1),
              "first_token": round(max(x["ttft"] for x in runs) * 1000)}
    print(n, out[n], flush=True)
json.dump(out, open(args[2], "w"), indent=1)
