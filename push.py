import base64, sys
from pathlib import Path
sys.path.insert(0, "/home/hatch/workspace/rea-overnight")
from gh import call
ROOT = Path(__file__).parent
files = ["README.md","generators.py","generators_v2.py","decision_distill.py","push.py","tests/test_schema.py",
         "data/train.jsonl","data/holdout.jsonl","data/stats.json"]
s,d = call("GET","/repos/phon-t/decision-distill-data")
if s==404:
    s,d = call("POST","/user/repos",{"name":"decision-distill-data","private":True,
        "description":"Decision-model distillation data (typed questions, calibrated probabilities)"})
    print("create",s)
s,ref = call("GET","/repos/phon-t/decision-distill-data/git/ref/heads/main")
parent = ref["object"]["sha"] if s==200 else None
print("parent",parent)
tree=[]
for f in files:
    s,blob=call("POST","/repos/phon-t/decision-distill-data/git/blobs",
        {"content":base64.b64encode((ROOT/f).read_bytes()).decode(),"encoding":"base64"})
    assert s in(200,201),(f,s,blob)
    tree.append({"path":f,"mode":"100644","type":"blob","sha":blob["sha"]})
body={"tree":tree}
if parent:
    s,pc=call("GET",f"/repos/phon-t/decision-distill-data/git/commits/{parent}")
    body["base_tree"]=pc["tree"]["sha"]
s,tr=call("POST","/repos/phon-t/decision-distill-data/git/trees",body); assert s in(200,201),(s,tr)
ident={"name":"Phon","email":"312635675+phon-t@users.noreply.github.com"}
cbody={"message":"Decision distillation v2: ~10k diverse procedural verified cases, AA-weighted mix",
       "tree":tr["sha"],"author":ident,"committer":{"name":"phon-t","email":ident["email"]}}
if parent: cbody["parents"]=[parent]
s,commit=call("POST","/repos/phon-t/decision-distill-data/git/commits",cbody); assert s in(200,201),(s,commit)
sha=commit["sha"]; print("commit",sha)
if parent:
    s,r=call("PATCH","/repos/phon-t/decision-distill-data/git/refs/heads/main",{"sha":sha})
else:
    s,r=call("POST","/repos/phon-t/decision-distill-data/git/refs",{"ref":"refs/heads/main","sha":sha})
print("ref",s)
s,tree_live=call("GET",f"/repos/phon-t/decision-distill-data/git/trees/{sha}?recursive=1")
print("live files",[t["path"] for t in tree_live["tree"]])
s,repo=call("GET","/repos/phon-t/decision-distill-data")
print("private",repo.get("private"),repo.get("html_url"))
