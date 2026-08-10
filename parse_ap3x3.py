js = open(r"C:\Users\andre\dc34-lights\ap3x.js", encoding="utf-8", errors="replace").read()
# dump from ag function through form submit
start = js.find("function ag(i)")
print(js[start : start + 3500])
print("\n\n==== form submit area ====")
idx = js.find("badge-form")
print(js[idx : idx + 2500])
