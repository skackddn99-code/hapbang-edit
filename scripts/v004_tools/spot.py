import json, sys
W = json.load(open(sys.argv[1], encoding="utf-8"))
def f(a, b):
    return " ".join(w[2].strip() + "[" + w[3][0] + "]" for w in W if a <= w[0] < b)
for name, a, b in [("intro", 20, 32), ("2:20", 135, 165), ("23:1x", 1395, 1420), ("3:24:3x", 12265, 12280), ("2:11", 7860, 7880)]:
    print(name, f(a, b))
