import re

js = open(r"C:\Users\andre\dc34-lights\ap3x.js", encoding="utf-8", errors="replace").read()

# extract around request/stop/validation
for needle in ["api/request", "api/stop", "badge_id", "not recognized", "Yo(", "function Yo", "og(", "normalize", "trim", "toUpper"]:
    i = 0
    found = 0
    while found < 5:
        j = js.find(needle, i)
        if j < 0:
            break
        print(f"\n===== {needle} @ {j} =====")
        print(js[max(0, j - 100) : j + 400])
        i = j + len(needle)
        found += 1

# find regex patterns
print("\n=== REGEX ===")
for m in re.finditer(r"/.{2,80}/[gimsuy]*", js):
    s = m.group(0)
    if any(k in s.lower() for k in ["badge", "zone", "gate", "id", "^", "\\d", "a-z"]):
        if len(s) < 100:
            print(s)
