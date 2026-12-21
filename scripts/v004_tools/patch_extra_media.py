"""Main-track clips that reach past their piece of source.mp4 (map.json) get their own short media cut from the raw recording.
Why (2026-12-20): cut_edits stretched a clip end past the source.mp4 piece, so the extra second played the NEXT piece
(next scene's audio/video) - user: "4번 끊겼는데?". Pieces in 06_build/extra/orig_<a>-<b>.mp4 (same encode as build_plan3 parts).
usage: py -3.12 patch_extra_media.py <draft dir>   (run after v4_post.py; patches every draft json with tracks)"""
import json, re, sys, uuid, copy, subprocess
from pathlib import Path
B = Path("C:/Users/YOU/Desktop/녹화파일/편집/06_build"); US = 1_000_000
MAP = json.load(open(B / "map.json", encoding="utf-8")); CL = json.load(open(B / "clips.json", encoding="utf-8"))
EX = [(float(m.group(1)), float(m.group(2)), f) for f in (B / "extra").glob("orig_*.mp4") if (m := re.match(r"orig_([\d.]+)-([\d.]+)\.mp4", f.name))]
def patch(P):
    D = json.load(open(P, encoding="utf-8"))
    main = next(t for t in D["tracks"] if t.get("name") == "메인"); vids = D["materials"]["videos"]; n = 0
    for c in CL:
        if any(m["src0"] - 1e-3 <= c["o0"] and c["o1"] <= m["src1"] + 1e-3 for m in MAP): continue
        ex = next((e for e in EX if e[0] <= c["o0"] and c["o1"] <= e[1]), None)
        if not ex: print("NO EXTRA MEDIA for clip", c["o0"], c["o1"], "- cut from the raw recording into extra/"); sys.exit(1)
        s = min(main["segments"], key=lambda s: abs(s["target_timerange"]["start"] / US - c["et"]))
        assert abs(s["target_timerange"]["start"] / US - c["et"]) < 0.05
        old = next(m for m in vids if m["id"] == s["material_id"]); new = copy.deepcopy(old)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ex[2])], capture_output=True, text=True).stdout)
        new.update(id=str(uuid.uuid4()).upper(), path=str(ex[2]).replace("\\", "/"), duration=int(dur * US), material_name=ex[2].name)
        vids.append(new); s["material_id"] = new["id"]
        s["source_timerange"]["start"] = int(round((c["o0"] - ex[0]) * US)); n += 1
        print(f"clip et {c['et']:.2f} orig {c['o0']}-{c['o1']} -> {ex[2].name}")
    P.write_text(json.dumps(D, ensure_ascii=False), encoding="utf-8"); print(P.name, "patched", n)

for f in Path(sys.argv[1]).glob("*.json"):
    try: d = json.load(open(f, encoding="utf-8"))
    except Exception: continue
    if isinstance(d, dict) and any(t.get("name") == "메인" for t in d.get("tracks", [])): patch(f)
