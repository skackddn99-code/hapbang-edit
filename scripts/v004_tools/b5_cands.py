import json,re,difflib
B="C:/Users/YOU/Desktop/녹화파일/편집/06_build/"
norm=lambda t: re.sub(r"[^가-힣a-zA-Z0-9]","",t or "")
it=json.load(open(B+"items_aligned.json",encoding="utf-8"))
L=open("C:/Users/YOU/Desktop/hapbang-edit-project/편집결과/v004/모르는것.html",encoding="utf-8").read().split("\n")
ALL="""f01 f02 f03 f04 f05 f06 f07 a13 a14 a15 b032 d09 e04 b039 b040 e05 47번 b043 b045 b046 48번 b047 b048 b049 49번 b052 a20 a21 b053 b054 b055 53번 b060 b057 b061 b062 b064 b065 b066 b067 a33 b072 b074 a39 b075 a40 a41 a42 b077 b078 b079 a44 b083 b084 64번 65번 66번 a46 59번 b087 b088 b089 b092 b093 70번
b012 b044 a49 a51 b094 b025 b026 b031 d07 d08 e06 b041 b050 a22 50번 51번 a23 52번 b056 a26 a27 b063 55번 a28 a29 a30 56번 a31 b068 a32 a34 b069 b070 b073 b076 a43 58번 61번 a47 a45 b082 62번 63번 b086 69번 68번 67번 b090 a52 54번 46번""".split()
C={}
for l in L:
    m=re.search(r"<span class=n>([^<]+)</span>",l)
    if not m: continue
    t=re.sub(r"<video.*?</video>","",l); t=re.sub(r"<[^>]+>"," ",t); t=re.sub(r"\s+"," ",t)
    C[m[1]]=(l,t)
out={}
for n in ALL:
    if n not in C: print("MISSING",n); continue
    l,t=C[n]; mo=re.search(r"원본 (\d+):(\d\d):(\d\d)",t); o=int(mo[1])*3600+int(mo[2])*60+int(mo[3])
    sm=re.search(r"(녕이|짱우)\s*:\s*(.+?)(?:\s\(참고|\s시간 보정|\s궁금한|\s여기는|\s메모|\s—|$)",t); spk,tx=(sm[1],sm[2]) if sm else ("?","")
    c=sorted([x for x in it if abs(x["s"]-(o+2))<5],key=lambda x:-difflib.SequenceMatcher(None,norm(x["text"]),norm(tx)).ratio())[:3]
    out[n]=dict(o=o,spk=spk,text=tx,done="✔" in l,c=[(x.get("id"),round(x["s"],2),x["speaker"],x["text"][:24],round(difflib.SequenceMatcher(None,norm(x["text"]),norm(tx)).ratio(),2)) for x in c])
    print(n,"✔" if "✔" in l else "",o,spk,repr(tx[:26]),"->",out[n]["c"][:2])
json.dump(out,open("b5_cands.json","w",encoding="utf-8"),ensure_ascii=False,indent=0)
