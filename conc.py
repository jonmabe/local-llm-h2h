"""Total speed with N requests at the same time. Usage: conc.py BASE MODEL OUT [effort|template]"""
import json, sys, time, types
from concurrent.futures import ThreadPoolExecutor
import h2h
c = h2h.Client(types.SimpleNamespace(base=sys.argv[1], model=sys.argv[2], think_style=(sys.argv[4:] or ["effort"])[0]))
things = ["rivers", "clocks", "bridges", "tea", "maps", "wool", "glass", "salt", "kites", "caves", "ships", "bees", "paper", "ice", "drums", "gardens"]
out = {}
for n in (1, 4, 8, 16):
    c.ask("Say hello.", max_tokens=20)
    t = time.perf_counter()
    with ThreadPoolExecutor(n) as ex:
        r = list(ex.map(lambda k: c.ask(f"Run {n}. Write a 600-word essay about the history of {things[k]}.", False, 800, 0.7), range(n)))
    out[n] = round(sum(x["tokens"] for x in r) / (time.perf_counter() - t), 1)
    print(n, out[n], flush=True)
json.dump(out, open(sys.argv[3], "w"))
