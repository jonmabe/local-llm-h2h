"""Coding tasks: (name, specification, reference function, input generator). Hidden tests compare with the reference."""
import datetime as D, heapq, re, statistics

def merge(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return out
def duration(s):
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", s, re.A)
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m and s else None
def calc(s):
    t, i = re.findall(r"\d+|[-+*()]", s), 0
    def atom():
        nonlocal i
        x = t[i]; i += 1
        if x == "-": return -atom()
        if x == "(":
            v = expr(); i += 1; return v
        return int(x)
    def term():
        nonlocal i
        v = atom()
        while i < len(t) and t[i] == "*": i += 1; v *= atom()
        return v
    def expr():
        nonlocal i
        v = term()
        while i < len(t) and t[i] in "+-":
            o = t[i]; i += 1; w = term(); v = v + w if o == "+" else v - w
        return v
    return expr()
def edit(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1): q.append(min(p[j] + 1, q[-1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]
def topo(n, edges):
    deg, adj = [0] * n, [[] for _ in range(n)]
    for a, b in edges: adj[a].append(b); deg[b] += 1
    h, out = [i for i in range(n) if not deg[i]], []
    heapq.heapify(h)
    while h:
        a = heapq.heappop(h); out.append(a)
        for b in adj[a]:
            deg[b] -= 1
            if not deg[b]: heapq.heappush(h, b)
    return out if len(out) == n else []
def palin(s):
    best = ""
    for i in range(len(s)):
        for j in range(i + 1, len(s) + 1):
            if j - i > len(best) and s[i:j] == s[i:j][::-1]: best = s[i:j]
    return best
def spiral(m):
    out, m = [], [list(r) for r in m]
    while m:
        out += m.pop(0)
        m = [list(r) for r in zip(*m)][::-1]
    return out
def csvline(s):
    out, cur, q, i = [], "", False, 0
    while i < len(s):
        c = s[i]
        if q:
            if c == '"':
                if s[i + 1:i + 2] == '"': cur += '"'; i += 1
                else: q = False
            else: cur += c
        elif c == '"': q = True
        elif c == ",": out.append(cur); cur = ""
        else: cur += c
        i += 1
    return out + [cur]
def wrap(s, w):
    lines = []
    for x in s.split():
        if lines and len(lines[-1]) + 1 + len(x) <= w: lines[-1] += " " + x
        else: lines.append(x)
    return lines
def unpack(s):
    st, cur, n = [], "", 0
    for c in s:
        if c.isdigit(): n = n * 10 + int(c)
        elif c == "[": st.append((cur, n)); cur, n = "", 0
        elif c == "]": p, k = st.pop(); cur = p + cur * k
        else: cur += c
    return cur
def medians(a, k): return [float(statistics.median(a[i:i + k])) for i in range(len(a) - k + 1)]
W = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
T = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
def spell(n):
    if n < 20: return W[n]
    if n < 100: return T[n // 10] + ("-" + W[n % 10] if n % 10 else "")
    if n < 1000: return W[n // 100] + " hundred" + (" " + spell(n % 100) if n % 100 else "")
    return spell(n // 1000) + " thousand" + (" " + spell(n % 1000) if n % 1000 else "")
def life(g):
    h, w = len(g), len(g[0])
    f = lambda r, c: sum(g[(r + a) % h][(c + b) % w] for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
    return [[int(f(r, c) == 3 or (g[r][c] and f(r, c) == 2)) for c in range(w)] for r in range(h)]
def cheapest(n, edges, s, t, k):
    d = [float("inf")] * n; d[s] = 0
    for _ in range(k):
        e = d[:]
        for a, b, c in edges: e[b] = min(e[b], d[a] + c)
        d = e
    return d[t] if d[t] < float("inf") else -1
def workday(s, n, hol):
    d = D.date.fromisoformat(s)
    while n:
        d += D.timedelta(1)
        if d.weekday() < 5 and d.isoformat() not in hol: n -= 1
    return d.isoformat()
def tobase(n, b):
    if not n: return "0"
    s, m = "", abs(n)
    while m: s = "0123456789abcdefghijklmnopqrstuvwxyz"[m % b] + s; m //= b
    return "-" * (n < 0) + s
def lru(cap, ops):
    c, out = {}, []
    for o in ops:
        if o[0] == "get":
            if o[1] in c: c[o[1]] = c.pop(o[1])
            out.append(c.get(o[1], -1))
        else:
            c.pop(o[1], None); c[o[1]] = o[2]
            if len(c) > cap: del c[next(iter(c))]
    return out
def semver(a, b):
    def key(v):
        core, _, pre = v.partition("-")
        return ([int(x) for x in core.split(".")], not pre, [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in pre.split(".")] if pre else [])
    x, y = key(a), key(b)
    return (x > y) - (x < y)
def ranges(a):
    out, a = [], sorted(set(a))
    for x in a:
        if out and x == out[-1][1] + 1: out[-1][1] = x
        else: out.append([x, x])
    return ",".join(str(p) if p == q else f"{p}-{q}" for p, q in out)
def rooms(iv):
    ev = sorted([(a, 1) for a, b in iv] + [(b, -1) for a, b in iv]); n = m = 0
    for _, d in ev: n += d; m = max(m, n)
    return m
def glob(p, s):
    d = [True] + [False] * len(s)
    for c in p:
        if c == "*":
            for j in range(1, len(s) + 1): d[j] = d[j] or d[j - 1]
        else: d = [False] + [d[j] and c in ("?", s[j]) for j in range(len(s))]
    return d[-1]

I = lambda r, a, b: r.randint(a, b)
S = lambda r, al, a, b: "".join(r.choice(al) for _ in range(I(r, a, b)))
def g_iv(r): return [[(a := I(r, 0, 60)), a + I(r, 0, 12)] for _ in range(I(r, 0, 9))]
def g_expr(r, d=3):
    if not d or r.random() < .25: return str(I(r, 0, 30))
    x = g_expr(r, d - 1) + r.choice(["+", "-", "*", " + ", " - "]) + g_expr(r, d - 1)
    return r.choice([x, f"({x})", f"-({x})"])
def g_nest(r, d=3): return "".join(S(r, "abc", 1, 2) if not d or r.random() < .5 else f"{I(r, 1, 11 if d > 2 else 3)}[{g_nest(r, d - 1)}]" for _ in range(I(r, 1, 3)))
def g_ver(r): return ".".join(str(I(r, 0, 11)) for _ in range(3)) + r.choice(["", "", "-alpha", "-alpha.1", "-alpha.beta", "-beta.2", "-beta.11", "-rc.1", "-1"])
def g_semver(r):
    a, b = g_ver(r), g_ver(r)
    return (a, a.split("-")[0] + ("-" + b.split("-")[1] if "-" in b else "")) if r.random() < .7 else (a, b)
TASKS = [
 ("merge_intervals", "merge_intervals(intervals): merge overlapping closed integer intervals given as [start, end] lists in any order. Intervals that share an endpoint merge ([1,3],[3,5] -> [1,5]), but [1,2],[3,4] stay apart. Return a list of [start, end] lists sorted by start.", merge, lambda r: (g_iv(r),)),
 ("parse_duration", "parse_duration(s): parse a string such as '1h30m15s', '45m' or '2h5s' into total seconds (int). The units h, m, s are each optional but must be in that order, each at most once, with a non-negative whole number of any size. Return None for an empty or invalid string, including any with spaces.", duration, lambda r: (r.choice(["", "1h30m15s", "90m", "5", "h", "1m1h", "2h5s", "1h 2m", "1h1h", "-5m", "1.5h", "0s", f"{I(r,0,99)}h{I(r,0,99)}m", f"{I(r,0,999)}s"]),)),
 ("evaluate", "evaluate(expr): evaluate an integer expression string with +, -, *, parentheses, unary minus and optional spaces. Do not use eval or exec. Return an int.", calc, lambda r: (g_expr(r),)),
 ("edit_distance", "edit_distance(a, b): Levenshtein distance between two strings.", edit, lambda r: (S(r, "abcd", 0, 12), S(r, "abcd", 0, 12))),
 ("topo_order", "topo_order(n, edges): nodes are 0..n-1 and each edge [a, b] means a comes before b. Return the lexicographically smallest topological order as a list, or [] if there is a cycle.", topo, lambda r: (n := I(r, 1, 8), [[a, b] if r.random() < .93 else [b, a] for a in range(n) for b in range(a + 1, n) if r.random() < .3])),
 ("longest_palindrome", "longest_palindrome(s): the longest palindromic substring. If several have the same length, return the leftmost. Return '' for ''.", palin, lambda r: (S(r, "abc", 0, 14),)),
 ("spiral", "spiral(matrix): the elements of a rectangular matrix in clockwise spiral order from the top left, as a flat list.", spiral, lambda r: ((lambda h, w: [[I(r, 0, 99) for _ in range(w)] for _ in range(h)])(I(r, 1, 5), I(r, 1, 5)),)),
 ("parse_csv_line", "parse_csv_line(line): split one CSV line into a list of string fields. Fields can be in double quotes, commas inside quotes are data, and \"\" inside quotes is one quote character. Keep spaces. An empty line gives ['']. Do not import the csv module.", csvline, lambda r: (",".join(r.choice(["", S(r, "ab ", 0, 5), '"' + S(r, "ab, ", 0, 5) + '"', '"x""y"', '""']) for _ in range(I(r, 1, 5))),)),
 ("wrap_text", "wrap_text(text, width): greedy word wrap. Split on whitespace, put as many words as fit in each line of at most width characters, joined by single spaces. A word longer than width stays whole on its own line. Return a list of lines ([] for no words).", wrap, lambda r: (" ".join(S(r, "abc", 1, 9) for _ in range(I(r, 0, 14))), I(r, 3, 16))),
 ("unpack", "unpack(s): expand strings such as '2[a3[b]]c' -> 'abbbabbbc'. A count of one or more digits comes before each bracket; brackets nest; other characters are lowercase letters.", unpack, lambda r: (g_nest(r),)),
 ("sliding_median", "sliding_median(nums, k): the median of each window of k consecutive numbers, as a list of floats. For even k, use the mean of the two middle values.", medians, lambda r: (a := [I(r, -20, 20) for _ in range(I(r, 1, 12))], I(r, 1, len(a)))),
 ("spell", "spell(n): the English words for an integer 0 <= n <= 999999, in lowercase, with a hyphen in 21-99 compounds and without 'and'. Example: 1342 -> 'one thousand three hundred forty-two'.", spell, lambda r: (r.choice([I(r, 0, 20), I(r, 20, 999), I(r, 1000, 999999), 1000 * I(r, 1, 999)]),)),
 ("life_step", "life_step(grid): one step of Conway's Game of Life on a grid of 0 and 1 (at least 3x3) whose edges wrap around (a torus). Return a new grid.", life, lambda r: ((lambda h, w: [[I(r, 0, 1) for _ in range(w)] for _ in range(h)])(I(r, 3, 6), I(r, 3, 6)),)),
 ("cheapest", "cheapest(n, edges, src, dst, k): directed edges [a, b, cost] with positive cost. Return the lowest total cost from src to dst with at most k edges, or -1 if there is none. If src == dst, return 0.", cheapest, lambda r: (n := I(r, 2, 7), [[I(r, 0, n - 1), I(r, 0, n - 1), I(r, 1, 30)] for _ in range(I(r, 0, 16))], I(r, 0, n - 1), I(r, 0, n - 1), I(r, 1, 4))),
 ("add_workdays", "add_workdays(start, n, holidays): start is 'YYYY-MM-DD'. Return the date string n working days after start (n >= 0). Saturdays, Sundays and dates in the holidays list are not working days. The start date does not count; for n = 0 return start unchanged.", workday, lambda r: ((D.date(2026, 1, 1) + D.timedelta(I(r, 0, 700))).isoformat(), I(r, 0, 25), [(D.date(2026, 1, 1) + D.timedelta(I(r, 0, 700))).isoformat() for _ in range(40)])),
 ("to_base", "to_base(n, base): the integer n (can be negative) as a string in base 2 to 36 with lowercase digits.", tobase, lambda r: (I(r, -5000, 5000) * I(r, 0, 1), I(r, 2, 36))),
 ("run_lru", "run_lru(capacity, ops): simulate an LRU cache. Each op is ['put', key, value] or ['get', key]. Both make the key the most recently used. When a put makes the size larger than capacity, remove the least recently used key. Return the list of get results, with -1 for a missing key.", lru, lambda r: (I(r, 1, 4), [["put", I(r, 1, 6), I(r, 1, 99)] if r.random() < .5 else ["get", I(r, 1, 6)] for _ in range(I(r, 0, 25))])),
 ("compare_semver", "compare_semver(a, b): compare two versions by Semantic Versioning 2.0 precedence, including pre-release identifiers such as 1.0.0-alpha.1. There is no build metadata. Return -1, 0 or 1.", semver, g_semver),
 ("compress_ranges", "compress_ranges(nums): turn a list of non-negative integers (any order, with possible duplicates) into a string such as '1-3,5,8-9'. Two consecutive numbers also form a range. Return '' for an empty list.", ranges, lambda r: ([I(r, 0, 25) for _ in range(I(r, 0, 18))],)),
 ("glob_match", "glob_match(pattern, s): True if the full string matches the pattern, where * is any sequence (also empty) and ? is exactly one character. Do not use fnmatch or re.", glob, lambda r: (S(r, "ab*?", 0, 7), S(r, "ab", 0, 8)))]
