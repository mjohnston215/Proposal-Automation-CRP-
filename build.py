import json,glob,os,sys
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
base=open(S+"/v28/base_v47.html",encoding="utf-8").read()
js=open(S+"/v28/v28.js",encoding="utf-8").read()
tar={}
for f in sorted(glob.glob(S+"/acop/a*_acop.json")):
    try:
        for t in json.load(open(f)):
            if t.get("id") and t.get("acop_c_kwh") is not None: tar[t["id"]]=t
    except Exception as e: print("skip",f,e)
paths=json.load(open(S+"/geo/state_paths.json"))
prof={}
for f in sorted(glob.glob(S+"/utilprof/g*_profiles.json")):
    try:
        for p in json.load(open(f)):
            if p.get("id"): prof[p["id"]]={k:p.get(k) for k in("programs","ix","considerations","sources","confidence")}
    except Exception as e: print("skip",f,e)
d=lambda o:json.dumps(o,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
A=json.load(open(S+"/eia/acop_eia.json"))
eia={k:[v["acop"],v["acopPrior"],1 if v.get("short") else 0,v.get("eia"),v.get("eiaName")] for k,v in A.items()}
js=js.replace("__TARIFF__",d(tar)).replace("__EIA__",d(eia)).replace("__LF__",d(json.load(open(S+"/acop/load_factors.json")))).replace("__PATHS__",d(paths)).replace("__PROFILES__",d(prof))
i=base.rindex("</body>")
out=base[:i]+"<script>\n"+js+"\n</script>\n"+base[i:]
out=out.replace('<span>v14 · real data only</span>','<span>v28 · real data only</span>').replace(',["erics","Eric S"]','')
open(S+"/crp_hub.html","w",encoding="utf-8").write(out)
print("profiles",len(prof),"tariff",len(tar),"size",len(out)/1e6)
