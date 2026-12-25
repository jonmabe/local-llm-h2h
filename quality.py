#!/usr/bin/env python3
"""Harder quality test: 300 prompts, thinking off, code-graded, the same prompts for each server.
WARNING: this program runs code that the model writes. Use a container or a spare account.
  python3 quality.py --base http://127.0.0.1:5991/v1 --model qwen4 --out results/q-basalt.json
  python3 quality.py --compare results/q-basalt.json results/q-fp8.json"""
import argparse, json, math, os, random, re, subprocess, sys, tempfile, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import h2h
from codetasks import TASKS

def fn(name, desc, req, **props):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object", "properties": props, "required": req}}}
s, n = {"type": "string"}, {"type": "integer"}
def d(t, x): return {**t, "description": x}
TOOLS = [
    fn("get_weather", "Current weather for a city.", ["city"], city=s, unit={"type": "string", "enum": ["celsius", "fahrenheit"]}),
    fn("get_forecast", "Weather forecast for the next days.", ["city", "days"], city=s, days=n),
    fn("create_event", "Add a calendar event.", ["title", "date", "start"], title=s, date=d(s, "YYYY-MM-DD"), start=d(s, "24-hour HH:MM"), minutes=d(n, "Length in minutes")),
    fn("delete_event", "Delete a calendar event by its ID.", ["event_id"], event_id=s),
    fn("find_events", "List the calendar events on one date.", ["date"], date=d(s, "YYYY-MM-DD")),
    fn("send_email", "Send an email.", ["to", "subject", "body"], to=s, subject=s, body=s),
    fn("search_files", "Search file contents under a folder.", ["pattern", "folder"], pattern=s, folder=s, max_results=n),
    fn("read_file", "Read a file.", ["path"], path=s, first_line=n, last_line=n),
    fn("convert_currency", "Convert money at the current rate.", ["amount", "from_code", "to_code"], amount={"type": "number"}, from_code=d(s, "ISO 4217 code"), to_code=d(s, "ISO 4217 code"))]

def tool_tests(r, count):
    out = []
    for i in range(count):
        c, c2 = r.sample(["Paris", "Lagos", "Osaka", "Quito", "Oslo", "Perth"], 2); day = f"2027-0{r.randint(1,9)}-{r.randint(10,28)}"; k = r.randint(2, 9)
        h = r.randint(1, 7); ev = f"evt_{r.randint(1000,9999)}"; who = r.choice(["ana", "li", "omar"]) + "@example.com"; a = r.randint(20, 900); hist = None
        p, want = [
            (f"What is the weather in {c} right now, in fahrenheit?", [("get_weather", dict(city=c, unit="fahrenheit"))]),
            (f"Will it rain in {c} during the next {k} days?", [("get_forecast", dict(city=c, days=k))]),
            (f"Put 'Dentist' on my calendar for {day} at {h}:30 in the afternoon, for {k*10} minutes.", [("create_event", dict(title="Dentist", date=day, start=f"{h+12}:30", minutes=k * 10))]),
            (f"Compare the current weather in {c} and {c2}, both in celsius.", [("get_weather", dict(city=c, unit="celsius")), ("get_weather", dict(city=c2, unit="celsius"))]),
            (f"Show me lines {k} to {k+a} of /srv/app/log{k}.txt.", [("read_file", dict(path=f"/srv/app/log{k}.txt", first_line=k, last_line=k + a))]),
            (f"Look for TODO({who[:3]}) in /home/me/src{k}, and give me no more than {a} hits.", [("search_files", dict(pattern=f"TODO({who[:3]})", folder=f"/home/me/src{k}", max_results=a))]),
            (f"How many Japanese yen are {a}.50 Swiss francs?", [("convert_currency", dict(amount=a + .5, from_code="CHF", to_code="JPY"))]),
            (f"Without any lookup, what is {a} plus {k}? Reply with the number only.", str(a + k)),
            (f"Delete my 'Review' event on {day}.", [("find_events", dict(date=day))]),
            (f"Delete my 'Review' event on {day}.", [("delete_event", dict(event_id=ev))])][i % 10]
        if i % 10 == 9:
            others = [{"event_id": f"evt_{r.randint(100,999)}", "title": t} for t in ("Reviewers lunch", "Budget preview")]
            hist = [{"role": "assistant", "content": "", "tool_calls": [{"id": "call_1", "type": "function", "function": {"name": "find_events", "arguments": json.dumps({"date": day})}}]},
                    {"role": "tool", "tool_call_id": "call_1", "content": json.dumps([others[0], {"event_id": ev, "title": "Review"}, others[1]])}]
        out.append((p, hist, want))
    return out

def tool_ok(m, want):
    calls = m.get("tool_calls") or []
    if isinstance(want, str): return not calls and (m.get("content") or "").strip().rstrip(".") == want
    try: got = [(c["function"]["name"], json.loads(c["function"]["arguments"])) for c in calls]
    except ValueError: return False
    key = lambda x: json.dumps([x[0], {k: v.lower() if isinstance(v, str) else float(v) if isinstance(v, (int, float)) else v for k, v in x[1].items()}], sort_keys=True)
    return sorted(map(key, got)) == sorted(map(key, want))

RUNNER = r'''
import json, sys, resource
for k, v in ((resource.RLIMIT_CPU, 8), (resource.RLIMIT_AS, 2**30)):
    try: resource.setrlimit(k, (v, v))
    except (ValueError, OSError): pass   # macOS refuses the memory limit
j = json.load(sys.stdin); g = {"__name__": "m"}; exec(j["code"], g); print("@@" + json.dumps([g[j["name"]](*a) for a in j["args"]]))
'''
def no_network():
    """The command prefix that blocks the network, if this system permits it."""
    if sys.platform == "linux":
        try:
            if subprocess.run(["unshare", "-rn", "true"], capture_output=True).returncode == 0: return ["unshare", "-rn"]
        except OSError: pass
    print("Note: the network is not blocked for the code of the model on this system.", file=sys.stderr)
    return []
PREFIX = None

def code_ok(text, task, r):
    global PREFIX
    if PREFIX is None: PREFIX = no_network()
    name, _, ref, gen = task
    blocks = re.findall(r"```(?:python|py)?\n(.*?)```", text, re.S)
    args = [list(gen(r)) for _ in range(60)]
    want = json.loads(json.dumps([ref(*json.loads(json.dumps(a))) for a in args]))
    with tempfile.TemporaryDirectory() as t:
        try: p = subprocess.run(PREFIX + [sys.executable, "-I", "-c", RUNNER], input=json.dumps({"code": max(blocks, key=len) if blocks else text, "name": name, "args": args}), capture_output=True, text=True, timeout=20, cwd=t, env={"PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired: return False
    got = [x for x in p.stdout.splitlines() if x.startswith("@@")]
    return bool(got) and json.loads(got[-1][2:]) == want

def logs(r, count):
    out = []
    for i in range(count):
        rows = [(x, r.choice(h2h.VENDORS), r.randrange(40, 980), r.choice(h2h.STATUS), r.randrange(10000, 99999)) for x in sorted(r.choices(range(1, 31), k=70))]
        v, st = r.choice(h2h.VENDORS), r.choice(h2h.STATUS); m = [x for x in rows if x[1] == v]
        q, a = [(f"How many entries does {v} have?", len(m)), (f"What is the total dollar amount of all entries for {v}?", sum(x[2] for x in m)),
                (f"How many entries for {v} have the status '{st}'?", sum(x[3] == st for x in m)), (f"How many entries have an amount above $700?", sum(x[2] > 700 for x in rows))][i % 4]
        out.append(("Vendor log:\n" + "\n".join(f"2026-11-{x[0]:02d} | {x[1]} | INV-{x[4]} | ${x[2]}.00 | {x[3]}" for x in rows) + f"\n\n{q}\nWork through the matching entries, then give only the final number on the last line.", h2h.number_is(a)))
    return out

def first_number_is(want):   # the reply can add an explanation after the code
    return lambda t: (re.findall(r"\d+", t) or [""])[0] == str(want)

def docs(r, count):
    out = []
    for k in range(count // 10):
        t = [f"Section {j}. The {r.choice(['north','south','east','west'])} team reviewed the {r.choice(['schedule','budget','inventory'])} for week {r.randrange(1,52)} and recorded {r.randrange(10,900)} routine items. No change was necessary, and the supervisor signed the form before the shift ended." for j in range(1250)]
        f = []
        for x in h2h.NOUNS[:10]:   # each unit has an old code and a newer one
            a, b = r.sample(h2h.PLACES, 2); old, new, oth = r.sample(range(1000, 9999), 3); i, j = sorted(r.sample(range(20, 1230), 2))
            f.append((x, a, new)); t[i] += f" Note: the {x} at {a} has the service code {old}."; t[j] += f" Correction: the {x} at {a} now has the service code {new}."; t[r.randrange(20, 1230)] += f" Note: the {x} at {b} has the service code {oth}."
        out += [("\n".join(t) + f"\n\nWhat is the current service code of the {x} at {a}? Reply with the number only.", first_number_is(c)) for x, a, c in f]
    return out

def compare(a, b):
    a, b = (json.load(open(x)) for x in (a, b)); tot = [0, 0]
    def line(k, x, y):
        l, r = sum(p and not q for p, q in zip(x, y)), sum(q and not p for p, q in zip(x, y)); m = l + r
        p = min(1, 2 * sum(math.comb(m, i) for i in range(min(l, r) + 1)) / 2 ** m) if m else 1
        print(f"{k:12} {sum(x)}/{len(x)}  {sum(y)}/{len(y)}  only-first {l}  only-second {r}  p={p:.3f}")
    print(a["label"], "|", b["label"]); ks = list(a["ok"])
    for k in ks: line(k, a["ok"][k], b["ok"][k])
    line("all", sum((a["ok"][k] for k in ks), []), sum((b["ok"][k] for k in ks), []))

def main():
    p = argparse.ArgumentParser(); p.add_argument("--base"); p.add_argument("--model"); p.add_argument("--out"); p.add_argument("--label", default="")
    p.add_argument("--compare", nargs=2); p.add_argument("--scale", type=float, default=1)
    p.add_argument("--think-style", choices=["effort", "template"], default="effort"); a = p.parse_args()
    if a.compare: return compare(*a.compare)
    def chat(msgs, tokens, temp=0.0, **kw):
        body = dict(model=a.model, messages=msgs, max_tokens=tokens, temperature=temp, **kw)
        body.update({"reasoning_effort": "none"} if a.think_style == "effort" else {"chat_template_kwargs": {"enable_thinking": False}})
        q = urllib.request.Request(a.base + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("H2H_API_KEY", "none")})
        c = json.load(urllib.request.urlopen(q, timeout=900))["choices"][0]; return c["message"], c["finish_reason"]
    R, z = random.Random, lambda x: x[:max(1, int(len(x) * a.scale))]
    def plain(t, k):
        m, f = chat([{"role": "user", "content": t[0]}], k); return bool(t[1](m.get("content") or "")), m.get("content") or "", f
    def tool(t):
        m, f = chat([{"role": "user", "content": t[0]}] + (t[1] or []), 600, tools=TOOLS); return tool_ok(m, t[2]), json.dumps([t[0], m.get("content"), m.get("tool_calls"), t[2]]), f
    def code(t):
        i, task = t; m, f = chat([{"role": "user", "content": f"Write the Python 3 function {task[1]}\nUse only the standard library. Reply with one Python code block and nothing else."}], 3000, 0.7, seed=i)
        return code_ok(m.get("content") or "", task, R(i)), task[0] + "\n" + (m.get("content") or ""), f
    jobs = {"tool calls": (tool, z(tool_tests(R(11), 100))), "code": (code, z([(i, t) for i, t in enumerate(TASKS * 3)])),
            "long logs": (lambda t: plain(t, 3000), z(logs(R(12), 100))), "50k docs": (lambda t: plain(t, 40), z(docs(R(13), 40)))}
    out = {"eval_version": h2h.EVAL_VERSION, "label": a.label, "ok": {}, "replies": {}, "errors": 0}
    for k, (f, tests) in jobs.items():
        def safe(t):
            try: return f(t)
            except Exception as e: return False, f"ERROR {type(e).__name__} {e}", "error"
        t0 = time.time()
        with ThreadPoolExecutor(4) as ex: rs = list(ex.map(safe, tests))
        out["ok"][k] = [x[0] for x in rs]; out["replies"][k] = [(i, x[0], x[2], x[1]) for i, x in enumerate(rs)]; out["errors"] += sum(x[2] == "error" for x in rs)
        print(f"{k}: {sum(out['ok'][k])}/{len(rs)} in {time.time()-t0:.0f} s", flush=True)
    json.dump(out, open(a.out, "w"), indent=1); print("request errors:", out["errors"])
if __name__ == "__main__": main()
