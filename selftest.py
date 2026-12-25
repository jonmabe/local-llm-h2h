"""Check the graders: each reference solution must pass and each empty solution must fail."""
import random, codetasks as C, quality as Q
src = open(C.__file__).read().split("I = lambda r")[0]
bad = []
for t in C.TASKS:
    for seed in range(3):
        if not Q.code_ok(f"```python\n{src}\n{t[0]} = {t[2].__name__}\n```", t, random.Random(seed)): bad.append(("reference failed", t[0], seed))
        if Q.code_ok(f"```python\ndef {t[0]}(*a): return None\n```", t, random.Random(seed)): bad.append(("empty passed", t[0], seed))
import json
for p, h, want in Q.tool_tests(random.Random(11), 100):
    good = {"content": want} if isinstance(want, str) else {"tool_calls": [{"function": {"name": n, "arguments": json.dumps(a)}} for n, a in want]}
    if not Q.tool_ok(good, want) or Q.tool_ok({"content": "no"}, want): bad.append(("tool grader", p))
print("graders OK" if not bad else bad); raise SystemExit(bool(bad))
