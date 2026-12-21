import json
B="C:/Users/YOU/Desktop/녹화파일/편집/"
M=json.load(open(B+"06_build/map.json",encoding="utf-8")); C=json.load(open(B+"06_build/clips.json",encoding="utf-8"))
def o2s_unused(t):
    for m in M:
        if m["src0"]<=t<m["src1"]: return m["new0"]+t-m["src0"]
o2s=lambda t: t  # 받아쓰기 시간 = source.mp4 시간 (subs key와 맞춰 확인)
def s2e(t):
    for c in C:
        if c["o0"]<=t<c["o0"]+c["d"]: return c["et"]+t-c["o0"]
def ts(x): return f"{int(x//60)}:{x%60:05.2f}"
raw=[]
for trk in ("mic","com"):
    for w in json.load(open(B+f"01_asr_{trk}/words.json",encoding="utf-8")):
        a=o2s(w[0]); e=s2e(a) if a is not None else None
        if e is not None and e<120: raw.append((trk,e,w[2],w[1]-w[0]))
# regroup words into lines per track by original segments
segs=[]
for trk in ("mic","com"):
    for s in json.load(open(B+f"01_asr_{trk}/segments.json",encoding="utf-8")):
        a=o2s(s["start"]); b=o2s(s["end"]-0.01)
        ea=s2e(a) if a is not None else None; eb=s2e(b) if b is not None else None
        if ea is None and eb is None: continue
        if ea is None or eb is None or eb<ea or eb-ea>(s["end"]-s["start"])+0.5:
            # segment crosses a cut: keep only the words that were kept
            ws=[w for w in json.load(open(B+f"01_asr_{trk}/words.json",encoding="utf-8")) if s["start"]-0.01<=w[0]<s["end"]]
            kept=[(s2e(o2s(w[0])) if o2s(w[0]) is not None else None,w) for w in ws]
            kept=[(e,w) for e,w in kept if e is not None]
            if not kept: continue
            ea=kept[0][0]; eb=kept[-1][0]+kept[-1][1][1]-kept[-1][1][0]; text="".join(w[2] for _,w in kept).strip()+" (일부 잘림)"
        else: text=s["text"].strip()
        if ea<120: segs.append((ea,eb,trk,text))
segs.sort()
S=json.load(open(B+"06_build/subs.json",encoding="utf-8"))
L=["얼라 v004 자막 비교 0:00~2:00 (시간 = 완성본3 영상 시간, 분:초.백분의1초)","",
"[A] Whisper 원래 받아쓰기 (사람이 고치기 전, large-v3)",
"  - 녹음 트랙이 두 개(mic, com)인데 두 사람 목소리가 양쪽에 다 들어가 있어 같은 말이 두 번씩 나옴. Whisper 원본에는 말한 사람 구분이 없음 → 말한 사람 칸은 트랙 이름.",
"  - 0:00~0:16은 타이틀(말 없음).",
"  - 편집에서 잘린 부분은 빠지고, 컷에 걸친 줄은 남은 단어만 '(일부 잘림)' 표시.",""]
spk={"mic":"mic트랙","com":"com트랙"}
for a,b,t,x in segs: L.append(f"{ts(a)}-{ts(b)}\t{spk[t]}\t{x}")
L+=["","[B] 최종 자막 (사람이 고친 것 반영, 영상에 나오는 그대로)",""]
for s in S:
    if s["s"]<120: L.append(f"{ts(s['s'])}-{ts(s['e'])}\t{s['spk']}\t{s['text'].replace(chr(10),' ')}")
open(B+"06_build/gemini_test/얼라_v004_자막_0-2분.txt","w",encoding="utf-8").write("\n".join(L)+"\n")
print("\n".join(L))
