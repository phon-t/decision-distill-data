#!/usr/bin/env python3
"""Decision-model distillation pilot (TypeSafe/Jev-style typed questions).

Mix mirrors AA Decision Index v2.1 weights. Procedural ground truth first;
teacher (TokenRouter free DeepSeek, key from SpaceDive config, never printed)
only elicits calibrated probabilities for workplace judgement, checked
against a rubric argmax. Resumable: appends, dedups by case id.
Usage: python3 decision_distill.py --target 800 --seed 42
"""
import argparse, hashlib, json, os, random, re, time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import requests
from generators import (gen_document, gen_tool, gen_omniscience, gen_hle,
                        symmetry_variants, WORKPLACE_TEMPLATES, case, q_choice, q_score)

ROOT=Path(__file__).parent; DATA=ROOT/"data"
BASE="https://api.tokenrouter.com/v1"; MODEL="deepseek/deepseek-v4.1-flash-1214-free"

def load_key():
    k=os.environ.get("TOKENROUTER_API_KEY")
    if k: return k
    cfg=json.loads((Path.home()/".config/spacedive/spacedive-config.json").read_text())
    for p in cfg["settings"]["providers"]:
        if "tokenrouter" in p.get("baseUrl","") and p.get("apiKey"): return p["apiKey"]
    raise SystemExit("No TokenRouter key found")

def teacher_workplace(key,rng,n,stats):
    """Batch-elicit probabilities over rubric options + severity score."""
    scenarios=[]
    for i in range(n):
        text,opts,correct=rng.choice(WORKPLACE_TEMPLATES)
        ctx=f"Context: {rng.choice(['a 6-person startup team','a 40-person department','a remote product team','a hospital admin unit','a logistics firm','a school office'])}, quarter {rng.randint(1,4)}, manager {rng.choice(['present','absent','new to the role'])}. "
        scenarios.append((ctx+text,opts,correct))
    out=[]; B=20
    sess=requests.Session()
    for s in range(0,len(scenarios),B):
        batch=scenarios[s:s+B]
        items=[{"i":j,"scenario":t,"options":o} for j,(t,o,c) in enumerate(batch)]
        prompt=("You are calibrating a decision model. For each workplace scenario, give a probability "
          "distribution over the options (best professional judgement; avoid 1.0/0.0, use 0.55-0.95 for the best) "
          "and a severity score 0-1. Reply ONLY with a JSON array: "
          '[{"i":0,"probs":[0.1,0.7,0.1,0.1],"severity":0.4},...]\n'+json.dumps(items))
        delay=30; data=None
        for attempt in range(3):
            try:
                r=sess.post(f"{BASE}/chat/completions",
                    headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},
                    json={"model":MODEL,"temperature":0.3,"max_tokens":3000,
                          "messages":[{"role":"user","content":prompt}]},timeout=300)
            except requests.RequestException:
                stats["net_errors"]+=1; time.sleep(delay); delay=min(delay*2,300); continue
            if r.status_code==200:
                stats["calls"]+=1
                txt=r.json()["choices"][0]["message"]["content"]
                m=re.search(r"\[.*\]",txt,re.S)
                if m:
                    try: data=json.loads(m.group(0))
                    except Exception: stats["parse_failures"]+=1
                break
            stats[f"http_{r.status_code}"]=stats.get(f"http_{r.status_code}",0)+1
            if r.status_code in(429,500,502,503,504,524):
                print(f"  HTTP {r.status_code}, backoff {delay}s",flush=True)
                time.sleep(delay); delay=min(delay*2,300); continue
            break
        if not data:
            stats["teacher_batches_failed"]+=1; continue
        by_i={d.get("i"):d for d in data if isinstance(d,dict)}
        for j,(text,opts,correct) in enumerate(batch):
            d=by_i.get(j)
            if not d or len(d.get("probs",[]))!=len(opts): stats["rejected"]+=1; continue
            probs=[max(0.01,min(0.97,float(p))) for p in d["probs"]]
            tot=sum(probs); probs=[round(p/tot,4) for p in probs]
            probs[probs.index(max(probs))]=round(probs[probs.index(max(probs))]+(1-sum(probs)),4)
            argmax=max(range(len(opts)),key=lambda k:probs[k])
            verified=(argmax==correct)
            if not verified: stats["rubric_mismatch"]+=1
            qs=[{"id":"action","type":"choice","instructions":"What is the best action?",
                 "options":opts,"target_probs":{o:probs[k] for k,o in enumerate(opts)},
                 "category":"workplace","source":"teacher+rubric","verified":verified},
                q_score("severity","Rate severity/urgency (0=trivial,1=critical).",[0,1],
                        max(0,min(1,float(d.get("severity",0.5)))),"workplace","teacher",False)]
            out.append(case(text,qs,"workplace","teacher+rubric",verified))
        print(f"  workplace {len(out)}/{n}",flush=True); time.sleep(10)
    if len(out)<n:  # quota fallback: rubric probabilities, verified argmax
        stats["rubric_fallback"]=n-len(out)
        for text,opts,correct in scenarios[len(out):]:
            conf=rng.uniform(.68,.88); rest=(1-conf)/(len(opts)-1)
            probs={o:(round(conf,4) if k==correct else round(rest,4)) for k,o in enumerate(opts)}
            probs[opts[correct]]=round(probs[opts[correct]]+(1-sum(probs.values())),4)
            qs=[{"id":"action","type":"choice","instructions":"What is the best action?",
                 "options":opts,"target_probs":probs,"category":"workplace",
                 "source":"procedural_rubric","verified":True},
                q_score("severity","Rate severity/urgency (0=trivial,1=critical).",[0,1],
                        round(rng.uniform(.3,.8),3),"workplace","procedural_rubric",False)]
            out.append(case(text,qs,"workplace","procedural_rubric",True))
    return out

def validate(c):
    assert c["state"] and c["questions"]
    for q in c["questions"]:
        assert q["type"] in("choice","noul","score")
        if q["type"] in("choice","noul"):
            assert abs(sum(q["target_probs"].values())-1)<0.002, q
            assert set(q["target_probs"])==set(q["options"])
            assert all(0<p<1 for p in q["target_probs"].values())
        else:
            assert 0<=q["target_score"]<=1
    return True

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--target",type=int,default=800)
    ap.add_argument("--seed",type=int,default=42); ap.add_argument("--no-teacher",action="store_true")
    args=ap.parse_args(); rng=random.Random(args.seed)
    DATA.mkdir(exist_ok=True)
    # AA weights: document .30 workplace .15 tool .10 omniscience .15 hle .15 symmetry .15
    n=args.target
    counts={"document":int(n*.30),"workplace":int(n*.15),"tool_calling":int(n*.10),
            "omniscience":int(n*.15),"hle":int(n*.15)}
    counts["symmetry"]=n-sum(counts.values())
    stats={"calls":0,"net_errors":0,"parse_failures":0,"rejected":0,
           "rubric_mismatch":0,"teacher_batches_failed":0}
    cases=[]
    cases+=gen_document(rng,counts["document"])
    cases+=gen_tool(rng,counts["tool_calling"])
    cases+=gen_omniscience(rng,counts["omniscience"])
    cases+=gen_hle(rng,counts["hle"])
    if args.no_teacher:
        cases+=gen_document(rng,counts["workplace"])  # placeholder, marked document
    else:
        cases+=teacher_workplace(load_key(),rng,counts["workplace"],stats)
    cases+=symmetry_variants(cases,rng,counts["symmetry"])
    # dedup (state+questions), validate
    seen=set(); uniq=[]
    for c in cases:
        h=hashlib.sha256(json.dumps([c["state"],[(q["id"],q.get("options")) for q in c["questions"]]],sort_keys=True).encode()).hexdigest()
        if h in seen: continue
        seen.add(h); validate(c); uniq.append(c)
    rng.shuffle(uniq)
    holdout=[c for c in uniq if int(c["id"][:8],16)%100<15]
    train=[c for c in uniq if c not in holdout]
    for name,rows in[("train",train),("holdout",holdout)]:
        with open(DATA/f"{name}.jsonl","w") as f:
            for c in rows: f.write(json.dumps(c,ensure_ascii=False)+"\n")
    cat=Counter(c["category"] for c in uniq)
    ver=sum(1 for c in uniq if c["verified"])
    qtypes=Counter(q["type"] for c in uniq for q in c["questions"])
    summary={"total_cases":len(uniq),"train":len(train),"holdout":len(holdout),
      "by_category":dict(cat),"question_types":dict(qtypes),
      "verified_cases":ver,"verified_rate":round(ver/len(uniq),3),
      "teacher":MODEL,"teacher_stats":stats,"seed":args.seed,
      "ts":datetime.now(timezone.utc).isoformat()}
    (DATA/"stats.json").write_text(json.dumps(summary,indent=1))
    print(json.dumps(summary,indent=1))

if __name__=="__main__": main()
