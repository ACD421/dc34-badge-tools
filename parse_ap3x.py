import re

js = open(r"C:\Users\andre\dc34-lights\ap3x.js", encoding="utf-8", errors="replace").read()
print("len", len(js))

# absolute URLs
urls = sorted(set(re.findall(r"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+", js)))
print("\n=== URLS ===")
for u in urls:
    print(u)

# interesting strings
for needle in [
    "badge",
    "park_zone",
    "access_gate",
    "execute-api",
    "lambda",
    "vend",
    "session",
    "maintenance",
    "cloudfront",
    "amazonaws",
    "fetch(",
    "POST",
    "Bearer",
    "Authorization",
]:
    idx = [m.start() for m in re.finditer(re.escape(needle), js, re.I)]
    print(f"\n=== {needle} ({len(idx)} hits) ===")
    for i in idx[:8]:
        print(repr(js[max(0, i - 40) : i + 80]))
