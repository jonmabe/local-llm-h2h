#!/usr/bin/env python3
"""Head-to-head benchmark for local model servers. Standard library only.

It generates every prompt from a fixed seed, so each machine gets the same
tests. Code grades every answer. No model grades an answer.

  python3 h2h.py --base http://127.0.0.1:8080/v1 --model qwen4 --out result.json
  Add --think-style template for vLLM with Qwen 3.x. The default is "effort".
"""
import argparse, json, os, platform, random, re, statistics, subprocess, threading, time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SEED = 20261225
EVAL_VERSION = 1   # increase this when a change makes old results not comparable


def free_ram_gb():
    """RAM that a new program can use, in GB."""
    if platform.system() == "Darwin":
        out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
        page = int(re.search(r"page size of (\d+)", out).group(1))
        n = lambda k: int(re.search(re.escape(k) + r":\s+(\d+)", out).group(1))
        return (n("Pages free") + n("Pages inactive") + n("Pages speculative")
                + n("Pages purgeable")) * page / 1e9
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable"):
            return int(line.split()[1]) * 1024 / 1e9


def gpu_mem_mb(index):
    try:
        out = subprocess.run(
            ["nvidia-smi", f"--id={index}", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True,
            env={**os.environ, "PATH": os.environ["PATH"] + ":/usr/lib/wsl/lib"}).stdout
        return int(out.strip())
    except Exception:
        return None


class Monitor(threading.Thread):
    def __init__(self, gpu):
        super().__init__(daemon=True)
        self.gpu, self.low, self.vram, self.run_flag = gpu, 1e9, 0, True

    def run(self):
        while self.run_flag:
            self.low = min(self.low, free_ram_gb())
            if self.gpu is not None:
                self.vram = max(self.vram, gpu_mem_mb(self.gpu) or 0)
            time.sleep(1)


class Client:
    def __init__(self, a):
        self.a = a
        self.key = os.environ.get("H2H_API_KEY", "none")

    def ask(self, prompt, think=False, max_tokens=1024, temperature=None):
        body = {"model": self.a.model, "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens, "stream": True, "stream_options": {"include_usage": True}}
        if think:
            body.update(temperature=1.0, top_p=0.95, top_k=20)
        else:
            body["temperature"] = 0.0 if temperature is None else temperature
        if self.a.think_style == "effort":
            body["reasoning_effort"] = "high" if think else "none"
        else:
            body["chat_template_kwargs"] = {"enable_thinking": think}
        req = urllib.request.Request(self.a.base + "/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
        t0 = time.perf_counter()
        first = last = None
        text, reasoning, usage, finish = [], [], {}, None
        with urllib.request.urlopen(req, timeout=1800) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:") or line == "data: [DONE]":
                    continue
                d = json.loads(line[5:])
                if d.get("error"):
                    raise RuntimeError(str(d["error"])[:300])
                usage = d.get("usage") or usage
                for c in d.get("choices", []):
                    finish = c.get("finish_reason") or finish
                    delta = c.get("delta") or {}
                    think_part = delta.get("reasoning_content") or delta.get("reasoning")
                    if delta.get("content") or think_part:
                        last = time.perf_counter()
                        first = first or last
                    text.append(delta.get("content") or "")
                    reasoning.append(think_part or "")
        n, t1 = usage.get("completion_tokens", 0), time.perf_counter()
        ans = "".join(text)
        if "</think>" in ans:
            ans = ans.split("</think>")[-1]
        return {"text": ans.strip(), "tokens": n, "prompt_tokens": usage.get("prompt_tokens", 0),
                "ttft": (first or t1) - t0, "wall": t1 - t0, "finish": finish,
                "reasoning_chars": len("".join(reasoning)),
                "tps": (n - 1) / (last - first) if first and last > first and n > 20 else None}


# ---------- test generators: each returns a list of (prompt, check) ----------
VENDORS = ["Alder Supply", "Brightline Foods", "Cobalt Freight", "Dunmore Paper", "Eastgate Metals",
           "Fennel & Co", "Granite Tools", "Harbor Linen"]
STATUS = ["paid", "pending", "disputed"]


def last_line(t):
    lines = [x for x in t.strip().splitlines() if x.strip()]
    return lines[-1] if lines else ""


def number_is(want):
    def check(t):
        found = re.findall(r"-?\d[\d,]*(?:\.\d+)?", last_line(t).replace("$", ""))
        return bool(found) and abs(float(found[-1].replace(",", "")) - want) < 0.005
    return check


def text_is(want):
    return lambda t: want.lower() in last_line(t).lower()


def vendor_log(rng, count):
    tests = []
    for i in range(count):
        rows = [dict(day=d, v=rng.choice(VENDORS), amt=rng.randrange(40, 980), st=rng.choice(STATUS),
                     inv=f"INV-{rng.randrange(10000, 99999)}") for d in sorted(rng.choices(range(1, 31), k=28))]
        log = "\n".join(f"2026-11-{r['day']:02d} | {r['v']} | {r['inv']} | ${r['amt']}.00 | {r['st']}" for r in rows)
        v = rng.choice(rows)["v"]
        mine = [r for r in rows if r["v"] == v]
        kind = i % 5
        if kind == 0:
            q, c = f"How many entries does {v} have?", number_is(len(mine))
        elif kind == 1:
            q, c = f"What is the total dollar amount of all entries for {v}?", number_is(sum(r["amt"] for r in mine))
        elif kind == 2:
            st = rng.choice(STATUS)
            q, c = f"How many entries in the whole log have the status '{st}'?", number_is(sum(r["st"] == st for r in rows))
        elif kind == 3:
            big = max(rows, key=lambda r: r["amt"])
            while sum(r["amt"] == big["amt"] for r in rows) > 1:
                big["amt"] += 1
                log = "\n".join(f"2026-11-{r['day']:02d} | {r['v']} | {r['inv']} | ${r['amt']}.00 | {r['st']}" for r in rows)
            q, c = "Which invoice number has the largest amount?", text_is(big["inv"])
        else:
            q, c = f"What is the invoice number of the last entry in the log for {v}?", text_is(mine[-1]["inv"])
        tests.append((f"Vendor log:\n{log}\n\n{q}\nGive only the answer on the last line.", c))
    return tests


EMAILS = {
    "invoice": ["Attached is the bill for {m}. The balance of ${n} is due in 30 days.",
                "Our records show ${n} is still unpaid for order {k}. Please remit payment.",
                "Statement for {m}: amount owed ${n}. Bank details are on page 2.",
                "Reminder: payment of ${n} for the {m} delivery is now overdue."],
    "meeting": ["Can we move Thursday's call to {h} pm? The room is free then.",
                "Are you available on {m} {d} at {h}:00 to go through the plan together?",
                "Agenda attached for our {h} pm sync. Please confirm that you can attend.",
                "I need to cancel our get-together on {m} {d}. Does the next week work?"],
    "support": ["The app shows error {k} each time I sign in. How do I fix it?",
                "My unit stopped charging after {d} days. What should I try?",
                "I cannot reset my password. The link in the message gives a blank page, code {k}.",
                "The export button does nothing since the {m} update. Please help."],
    "spam": ["WINNER! Claim your ${n} gift card in the next {h} hours. Click now!!!",
             "Lose {d} pounds in a week with this one secret. Limited offer, act now.",
             "You are pre-approved for ${n}! No credit check. Reply with your bank PIN.",
             "Hot crypto tip: turn ${n} into a fortune by {m}. Guaranteed returns!"]}


def emails(rng, count):
    tests = []
    for i in range(count):
        label = list(EMAILS)[i % 4]
        body = EMAILS[label][(i // 4) % 4].format(
            m=rng.choice(["March", "April", "June", "October"]), n=rng.randrange(100, 9000),
            k=rng.randrange(1000, 9999), h=rng.randrange(2, 6), d=rng.randrange(3, 28))
        tests.append(("Sort this email into exactly one category: invoice, meeting, support, spam.\n"
                      f"Email: {body}\nReply with the category word only.",
                      lambda t, w=label: re.sub(r"[^a-z]", "", t.lower()) == w))
    return tests


NOUNS = ["pump", "ledger", "turbine", "archive", "greenhouse", "ferry", "kiln", "antenna", "reservoir", "loom",
         "beacon", "quarry"]
PLACES = ["Norwick", "Tallow Bay", "Ostrander", "Penhallow", "Quill Creek", "Ravensford"]


def long_document(rng, count):
    """Three documents of about 19,000 tokens, with 12 questions for each."""
    tests = []
    for doc in range(3):
        facts = [(n, rng.choice(PLACES), rng.randrange(1000, 9999)) for n in NOUNS]
        paras = [f"Section {j}. The {rng.choice(['north', 'south', 'east', 'west'])} team reviewed the "
                 f"{rng.choice(['schedule', 'budget', 'inventory', 'training plan'])} for week {rng.randrange(1, 52)} and "
                 f"recorded {rng.randrange(10, 900)} routine items. No change was necessary, and the supervisor signed "
                 f"the form before the {rng.choice(['morning', 'evening'])} shift ended." for j in range(420)]
        for k, (n, p, c) in enumerate(facts):
            paras.insert(15 + k * 34, f"Note: the {n} at {p} has the service code {c}.")
        text = "\n".join(paras)
        for n, p, c in facts:
            tests.append((f"{text}\n\nWhat is the service code of the {n}? Reply with the number only.", number_is(c)))
    return tests[:count]


def words(t):
    return re.findall(r"[A-Za-z']+", t)


def is_json(t, f):
    try:
        return bool(f(json.loads(t)))
    except Exception:
        return False


INSTRUCTIONS = [
    ("Write exactly five words about the sea. No punctuation.", lambda t: len(t.split()) == 5 and not re.search(r"[.,!?;:]", t)),
    ("List four fruits, one on each line, in alphabetical order, in lowercase. No bullets or numbers.",
     lambda t: (lambda l: len(l) == 4 and l == sorted(l) and t == t.lower() and all(re.fullmatch(r"[a-z ]+", x) for x in l))([x.strip() for x in t.splitlines() if x.strip()])),
    ('Return only JSON, with no code fence: an object with the keys "city" (string) and "digits" (a list of the integers 3, 1, 2 in that order).',
     lambda t: is_json(t, lambda d: set(d) == {"city", "digits"} and d["digits"] == [3, 1, 2])),
    ("Write one sentence about winter that does not contain the letter 'e'.", lambda t: len(words(t)) > 3 and "e" not in t.lower()),
    ("Write exactly three sentences about bread. Each sentence must start with the word 'Bread'.",
     lambda t: (lambda s: len(s) == 3 and all(x.startswith("Bread") for x in s))([x.strip() for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()])),
    ("Repeat the word 'echo' exactly 13 times, separated by single spaces. Write nothing else.", lambda t: t == " ".join(["echo"] * 13)),
    ("Reply in capital letters only, with exactly two sentences about trains.",
     lambda t: t == t.upper() and len(re.findall(r"[.!?](?:\s|$)", t)) == 2),
    ("Write the numbers from 20 down to 11, separated by commas with no spaces.", lambda t: t == ",".join(map(str, range(20, 10, -1)))),
    ("Write a title of exactly six words for a story about a lighthouse. Wrap it in double square brackets, like [[title]]. Write nothing else.",
     lambda t: bool(re.fullmatch(r"\[\[[^\[\]]+\]\]", t)) and len(t.strip("[]").split()) == 6),
    ("Write two paragraphs about rain, separated by one line that contains only ***. End the last paragraph with the exact words: the end",
     lambda t: len(re.findall(r"(?m)^\*\*\*$", t)) == 1 and t.endswith("the end"))]

MATH = [
    ("How many positive divisors does 5040 have?", 60),
    ("What is the remainder when 7^222 is divided by 13?", pow(7, 222, 13)),
    ("How many integers from 1 to 1000 are divisible by 3 or 5 but not by 15?", sum((n % 3 == 0 or n % 5 == 0) and n % 15 != 0 for n in range(1, 1001))),
    ("What is the sum of all prime numbers less than 100?", 1060),
    ("How many different arrangements do the letters of the word BANANA have?", 60),
    ("A train covers 180 km at 60 km/h and returns at 90 km/h. What is its average speed for the full trip, in km/h?", 72),
    ("What is the smallest positive integer n such that n leaves remainder 2 when divided by 3, 3 when divided by 5, and 2 when divided by 7?", 23),
    ("In how many ways can 10 identical balls go into 4 different boxes?", 286),
    ("What is the sum of the digits of 2^50?", sum(map(int, str(2 ** 50)))),
    ("The sides of a triangle are 13, 14 and 15. What is its area?", 84),
    ("How many trailing zeros does 250! have?", 62),
    ("If x + 1/x = 5, what is x^3 + 1/x^3?", 110)]


def fact_check(rng, count):
    tests = []
    for _ in range(count):
        facts = {p: rng.randrange(100, 999) for p in PLACES}
        src = " ".join(f"The {p} depot shipped {n} crates in October." for p, n in facts.items())
        claims, want = [], []
        for k, (p, n) in enumerate(facts.items(), 1):
            ok = rng.random() < 0.5
            claims.append(f"{k}. {p} shipped {n if ok else n + rng.choice([-10, 7, 100])} crates in October.")
            want.append("TRUE" if ok else "FALSE")
        tests.append((f"Source: {src}\n\nClaims:\n" + "\n".join(claims) +
                      "\n\nCheck each claim against the source. For each claim, write one line: the claim number, TRUE or "
                      "FALSE, and a one-sentence reason that quotes the source.",
                      lambda t, w=want: re.findall(r"\b(TRUE|FALSE)\b", t)[:6] == w))
    return tests


BRIEF_SOURCE = """Event: a four-day health technology conference in Los Angeles with about 8,000 attendees.
Team: six people. Two run the booth, two hold customer meetings, one gives a talk, one manages travel.
Budget: $84,000. Booth $31,000, travel $22,500, hotel $17,800, meals $6,200, shipping $4,100, reserve $2,400.
Goals: 40 qualified leads, 12 customer meetings, 3 partner agreements in draft, one talk with 150 people.
Last year: 26 leads, 9 meetings, 1 partner agreement. The booth was far from the main door. Wi-Fi failed for 3 hours.
Risks: the demo needs internet, two staff members have visa delays, the booth graphics ship from another state.
Dates: graphics ship on February 2, staff travel on February 14, booth setup on February 15, talk on February 17.
Open questions: who covers the booth during the talk, and whether to rent a lead scanner for $900."""


# ---------- runners ----------
def graded(client, name, tests, results, think=False, max_tokens=512):
    ok, runs, fails = 0, [], []
    t0 = time.time()
    for i, (prompt, check) in enumerate(tests):
        try:
            r = client.ask(prompt, think, max_tokens)
            good = bool(check(r["text"]))
        except Exception as e:
            r, good = {"text": f"ERROR {type(e).__name__}: {e}", "tokens": 0, "tps": None, "ttft": None, "finish": "error"}, False
        ok += good
        runs.append(r)
        if not good:
            fails.append({"i": i, "question": prompt[-220:], "answer": r["text"][-300:], "finish": r["finish"]})
    tps = [r["tps"] for r in runs if r["tps"]]
    results[name] = {"pass": ok, "total": len(tests), "seconds": round(time.time() - t0, 1),
                     "tokens": sum(r["tokens"] for r in runs), "fails": fails,
                     "errors": sum(r["finish"] == "error" for r in runs),
                     "ttft_median": statistics.median([r["ttft"] for r in runs if r["ttft"]] or [0]),
                     "prompt_tokens_median": statistics.median([r.get("prompt_tokens", 0) for r in runs]),
                     "tps": spread(tps)}
    print(f"{name}: {ok}/{len(tests)} in {results[name]['seconds']} s, tps {results[name]['tps']}", flush=True)


def spread(v):
    return {"low": round(min(v), 1), "median": round(statistics.median(v), 1), "high": round(max(v), 1), "mean": round(statistics.mean(v), 1), "n": len(v)} if v else None


def speed(client, name, prompts, results, max_tokens=900, temperature=0.7):
    runs = [client.ask(p, False, max_tokens, temperature) for p in prompts]
    results[name] = {"tps": spread([r["tps"] for r in runs if r["tps"]]), "wall_median": round(statistics.median(r["wall"] for r in runs), 2),
                     "end_to_end_best": round(max(r["tokens"] / r["wall"] for r in runs), 1),
                     "tokens_median": statistics.median(r["tokens"] for r in runs), "ttft_median": round(statistics.median(r["ttft"] for r in runs), 3)}
    print(name, results[name], flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base", required=True); p.add_argument("--model", required=True); p.add_argument("--out", required=True)
    p.add_argument("--think-style", choices=["effort", "template"], default="effort")
    p.add_argument("--label", default=""); p.add_argument("--gpu", type=int); p.add_argument("--quick", action="store_true"); p.add_argument("--speed-only", action="store_true")
    a = p.parse_args()
    c, res = Client(a), {}
    cut = (lambda t: t[:3]) if a.quick else (lambda t: t)
    start_free = free_ram_gb()
    mon = Monitor(a.gpu); mon.start()
    c.ask("Say hello.", max_tokens=30)
    c.ask("Write a short paragraph about rivers.", max_tokens=200)

    topics = ["a small town library", "learning to sail", "the history of bread", "a walk in the desert", "repairing an old radio"]
    speed(c, "writing_speed", cut([f"Write a 600-word essay about {t}." for t in topics]), res)
    speed(c, "code_speed", cut([f"Write a complete Python module with docstrings that implements {t}. Output only code." for t in
          ["an LRU cache", "a CSV report tool", "a binary search tree", "a rate limiter", "a text tokenizer"]]), res)
    speed(c, "brief", cut([f"Copy {i}. Write a 700-word planning brief for the team from these notes. Use headings, a budget "
                           f"table, a risk list and next steps.\n\n{BRIEF_SOURCE}" for i in range(5)]), res, 2500)
    # One warm request at a time, thinking off.
    speed(c, "prose_lighthouse", cut([f"Write a short story of about 700 words about a lighthouse keeper {x}."
          for x in ["who finds a message in a bottle", "on the last night before the light is automated", "during a great storm"]]), res, 1200)
    speed(c, "code_lru", ["Write a Python LRU cache class with type hints, docstrings and unit tests. Output only code."] * 3, res, 1500, 0.0)
    speed(c, "code_sqlite", ["Write a Python repository class for a SQLite 'users' table with create, get, list, update and "
          "delete methods, type hints, docstrings and a short usage example. Output only code."] * 5, res, 1500, 0.0)
    graded(c, "fact_check", cut(fact_check(random.Random(SEED + 5), 18)), res)
    if not a.speed_only:
        graded(c, "vendor_log_no_thinking", cut(vendor_log(random.Random(SEED + 1), 50)), res)
        graded(c, "email_sorting", cut(emails(random.Random(SEED + 2), 160)), res, max_tokens=30)
        graded(c, "long_document", cut(long_document(random.Random(SEED + 3), 36)), res, max_tokens=60)
        graded(c, "exact_instructions", cut(INSTRUCTIONS), res)
        graded(c, "math_thinking", cut([(q + "\nGive only the number on the last line.", number_is(n)) for q, n in MATH]), res, True, 12000)
        graded(c, "vendor_log_thinking", cut(vendor_log(random.Random(SEED + 4), 30)), res, True, 12000)

    t0 = time.perf_counter()
    with ThreadPoolExecutor(4) as ex:
        rs = list(ex.map(lambda t: c.ask(f"Write a 500-word essay about {t}.", False, 700, 0.7), topics[:4]))
    res["four_at_once"] = {"total_tps": round(sum(r["tokens"] for r in rs) / (time.perf_counter() - t0), 1)}
    print("four_at_once", res["four_at_once"], flush=True)
    mon.run_flag = False
    out = {"eval_version": EVAL_VERSION, "label": a.label, "model": a.model, "platform": platform.platform(), "seed": SEED, "date": time.strftime("%Y-%m-%d %H:%M"),
           "free_ram_gb_at_start": round(start_free, 1), "lowest_free_ram_gb": round(mon.low, 1),
           "peak_vram_mb": mon.vram or None, "results": res}
    json.dump(out, open(a.out, "w"), indent=1)
    print("lowest free RAM", out["lowest_free_ram_gb"], "GB; peak VRAM", out["peak_vram_mb"], "MB")


if __name__ == "__main__":
    main()
