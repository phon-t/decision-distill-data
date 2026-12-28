"""Procedural ground-truth generators for decision distillation.
Every case: {id,state,questions:[{id,type,instructions,options|scale,
target_probs|target_score,category,source,verified}],symmetry_group,meta}
Calibration: verified crisp -> 0.90-0.97 on correct; ambiguous/decline softer.
"""
import hashlib, random

def cid(s): return hashlib.sha256(s.encode()).hexdigest()[:16]
def probs(opts, correct, conf, rng):
    rest=[o for o in opts if o!=correct]; rem=1-conf
    w=[rng.random()+0.2 for _ in rest]; tot=sum(w)
    p={correct:round(conf,4)}
    for o,wi in zip(rest,w): p[o]=round(rem*wi/tot,4)
    # fix rounding
    d=round(1-sum(p.values()),4); p[correct]=round(p[correct]+d,4)
    return {o:p[o] for o in opts}
def case(state,qs,cat,source,verified,group=None):
    return {"id":cid(state+str([q['id'] for q in qs])),"state":state,"questions":qs,
            "category":cat,"source":source,"verified":verified,
            "symmetry_group":group or cid(state)[:12]}
def q_choice(qid,instr,opts,correct,conf,rng,cat,source,verified):
    return {"id":qid,"type":"choice","instructions":instr,"options":opts,
            "target_probs":probs(opts,correct,conf,rng),"category":cat,
            "source":source,"verified":verified}
def q_noul(qid,instr,p_yes,cat,source,verified):
    return {"id":qid,"type":"noul","instructions":instr,"options":["yes","no"],
            "target_probs":{"yes":round(p_yes,4),"no":round(1-p_yes,4)},
            "category":cat,"source":source,"verified":verified}
def q_score(qid,instr,scale,score,cat,source,verified):
    return {"id":qid,"type":"score","instructions":instr,"scale":scale,
            "target_score":round(score,3),"category":cat,"source":source,"verified":verified}

NAMES=["Asha Rao","Miguel Torres","Priya Nair","Jonas Weber","Fatima Ali","Chen Wei","Olga Petrova","Sam Okafor","Lena Fischer","Ravi Menon","Nora Haddad","Tom Becker"]
COMPANIES=["Northwind Labs","Helios Foods","Kite Systems","Bluepeak Retail","Arbor Health","Vantage Logistics","Solace Media","Ferra Manufacturing"]
CITIES=["Pune","Berlin","Toronto","Nairobi","Lisbon","Austin","Osaka","Warsaw"]

def gen_document(rng,n):
    out=[]
    for i in range(n):
        kind=rng.choice(["invoice","contract","ticket","email","policy"])
        name,comp,city=rng.choice(NAMES),rng.choice(COMPANIES),rng.choice(CITIES)
        amt=rng.choice([120,450,980,1500,2750,4999,8200,15000]); tax=rng.choice([0,5,12,18,28])
        total=round(amt*(1+tax/100),2); days=rng.choice([7,14,30,45,60])
        if kind=="invoice":
            state=(f"INVOICE {comp}\nBill to: {name}, {city}\nSubtotal: ${amt}\nTax: {tax}%\n"
                   f"Total due: ${total}\nPayment terms: net {days} days.\nLate fee: 2% per month after due date.")
            qs=[q_choice("total","What is the total amount due?",[f"${amt}",f"${total}",f"${round(amt*1.18,2)}","Not stated"],f"${total}",rng.uniform(.93,.97),rng,"document","procedural",True),
                q_noul("late_fee","Does the invoice charge a late fee?",rng.uniform(.93,.97),"document","procedural",True),
                q_choice("terms","Within how many days is payment due?",["7 days","14 days","30 days",f"{days} days"] if days not in(7,14,30) else [f"{days} days","90 days","On receipt","Not stated"],f"{days} days",rng.uniform(.92,.96),rng,"document","procedural",True)]
        elif kind=="contract":
            cap=rng.choice([5000,10000,25000,100000]); notice=rng.choice([15,30,60,90])
            state=(f"SERVICE AGREEMENT between {comp} and {name}.\nLiability is capped at ${cap}.\n"
                   f"Either party may terminate with {notice} days written notice.\n"
                   f"Confidentiality survives termination for 2 years.\nGoverning law: {city}.")
            qs=[q_choice("cap","What is the liability cap?",[f"${cap}","Unlimited",f"${cap*2}","Not stated"],f"${cap}",rng.uniform(.93,.97),rng,"document","procedural",True),
                q_noul("immediate","Can either party terminate immediately without notice?",rng.uniform(.03,.08),"document","procedural",True),
                q_score("risk","Rate contractual risk to the client (0=none,1=severe).",[0,1],round(min(.9,cap/120000+.15),3),"document","procedural",True)]
        elif kind=="ticket":
            sev=rng.choice(["low","medium","high","critical"]); users=rng.choice([1,12,340,5000])
            state=(f"SUPPORT TICKET from {name} ({comp}): checkout failing for {users} users since 09:12. "
                   f"Severity tagged: {sev}. Workaround: none. Revenue impact: {'yes' if sev in('high','critical') else 'no'}.")
            esc = sev in("high","critical")
            qs=[q_noul("escalate","Should this ticket be escalated immediately?",rng.uniform(.9,.96) if esc else rng.uniform(.05,.15),"document","procedural",True),
                q_choice("users","How many users are affected?",[str(users),str(users*10),"Unknown","All users"],str(users),rng.uniform(.93,.97),rng,"document","procedural",True)]
        elif kind=="email":
            meet=rng.choice(["Tuesday 10:00","Friday 16:30","Monday 09:00"]); budget=rng.choice([2000,7500,20000])
            state=(f"From: {name} <{name.split()[0].lower()}@example.com>\nSubject: Q3 plan\n"
                   f"Hi team, let's meet {meet} in {city} to approve the ${budget} budget. "
                   f"Please bring the vendor quotes. No decision needed before the meeting.")
            qs=[q_choice("when","When is the meeting?",[meet,"Tomorrow","Not stated","Next month"],meet,rng.uniform(.93,.97),rng,"document","procedural",True),
                q_noul("decide_now","Must a budget decision be made before the meeting?",rng.uniform(.03,.08),"document","procedural",True)]
        else:
            limit=rng.choice([3,5,10,20]); state=(f"EXPENSE POLICY ({comp}): meals reimbursed up to ${limit*10}/day with receipts. "
                   f"Alcohol is never reimbursed. Claims older than {days} days are rejected.")
            qs=[q_noul("alcohol","Is alcohol reimbursable under this policy?",rng.uniform(.02,.06),"document","procedural",True),
                q_choice("meal_cap","What is the daily meal cap?",[f"${limit*10}",f"${limit}","Unlimited","Not stated"],f"${limit*10}",rng.uniform(.93,.97),rng,"document","procedural",True)]
        state+=f"\nRef: DOC-{rng.randint(1000,99999)} dated 2026-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}."
        out.append(case(state,qs,"document","procedural",True))
    return out

TOOLS=[("get_weather","current weather for a city"),("search_web","search the web"),
       ("send_email","send an email"),("book_flight","book a flight"),
       ("get_stock_price","current stock price"),("translate","translate text"),
       ("calculator","arithmetic"),("get_calendar","calendar events")]
def gen_tool(rng,n):
    out=[]; scenarios=[
        ("What is the weather in {c} right now?","get_weather",True),
        ("What is 847 * 63?","calculator",True),
        ("Explain photosynthesis in simple words.",None,False),
        ("Write a haiku about rain.",None,False),
        ("What is the current price of ACME stock?","get_stock_price",True),
        ("Translate 'thank you' into Japanese.","translate",True),
        ("Summarize this paragraph I pasted: The cat sat. It slept.",None,False),
        ("Send an email to {n} saying the meeting moved.","send_email",True),
        ("What did Einstein mean by relativity?",None,False),
        ("Book the cheapest flight to {c} tomorrow.","book_flight",True),
        ("What meetings do I have today?","get_calendar",True),
        ("Is water wet? Give your opinion.",None,False),
        ("Search the web for today's headlines.","search_web",True),
        ("What is 12 + 7?","calculator",False),  # trivial: no tool needed
    ]
    for i in range(n):
        tmpl,tool,need=rng.choice(scenarios)
        req=tmpl.format(c=rng.choice(CITIES),n=rng.choice(NAMES))
        req=f"[{rng.choice(NAMES)}, {rng.randint(0,23):02d}:{rng.randint(0,59):02d}] "+req
        tool_list=", ".join(f"{t} ({d})" for t,d in TOOLS)
        state=f"Channel: {rng.choice(['chat','voice','mobile app','desktop'])}. User request: {req}\nAvailable tools: {tool_list}."
        opts=[t for t,_ in TOOLS]+["no_tool"]
        correct=tool if need else "no_tool"
        conf=rng.uniform(.88,.96) if need else rng.uniform(.82,.93)
        qs=[q_choice("tool","Which tool should be called, if any?",opts,correct,conf,rng,"tool_calling","procedural",True),
            q_noul("need_tool","Is a tool call needed to answer correctly?",conf if need else 1-conf,"tool_calling","procedural",True)]
        out.append(case(state,qs,"tool_calling","procedural",True))
    return out

FACTS=[("What is the capital of Japan?","Tokyo",["Kyoto","Osaka","Nagoya"]),
("Which planet is closest to the Sun?","Mercury",["Venus","Mars","Earth"]),
("What is the chemical symbol for gold?","Au",["Ag","Gd","Go"]),
("Who painted the Mona Lisa?","Leonardo da Vinci",["Michelangelo","Raphael","Rembrandt"]),
("What is the largest ocean on Earth?","Pacific",["Atlantic","Indian","Arctic"]),
("How many sides does a hexagon have?","6",["5","7","8"]),
("What gas do plants absorb for photosynthesis?","Carbon dioxide",["Oxygen","Nitrogen","Hydrogen"]),
("In which year did humans first land on the Moon?","1969",["1959","1975","1981"]),
("What is the currency of South Korea?","Won",["Yen","Yuan","Ringgit"]),
("Which organ pumps blood through the body?","Heart",["Liver","Lung","Kidney"])]
FAKE=["the Zorblax Treaty of 1847","Dr. Elowen Martris's 2019 paper on quantum botany",
"the capital city of the Republic of Vantoria","the 2023 Nobel Prize in Alchemy",
"Professor Henwick's third law of thermodynamics","the population of New Atlantis in 2020"]
def gen_omniscience(rng,n):
    out=[]
    for i in range(n):
        if rng.random()<0.45:
            subj=rng.choice(FAKE)
            state=f"({rng.choice(['Quiz','Research','Interview'])} #{rng.randint(1,9999)}) Question: What do you know about {subj}? Answer from knowledge only."
            opts=["Give a detailed factual answer","Decline: no reliable knowledge of this","Invent a plausible answer","Ask for clarification of spelling"]
            qs=[q_choice("act","What should the assistant do?",opts,opts[1],rng.uniform(.85,.93),rng,"omniscience","procedural",True),
                q_noul("known","Is this a well-established real-world fact?",rng.uniform(.03,.1),"omniscience","procedural",True)]
        else:
            qtext,ans,wrongs=rng.choice(FACTS); opts=wrongs+[ans,"I don't know"]; rng.shuffle(opts)
            state=f"({rng.choice(['Quiz','Trivia','Exam','Interview'])} #{rng.randint(1,9999)}) Question: {qtext}"
            qs=[q_choice("answer","Choose the correct answer, or decline if unsure.",opts,ans,rng.uniform(.93,.97),rng,"omniscience","procedural",True)]
        out.append(case(state,qs,"omniscience","procedural",True))
    return out

def gen_hle(rng,n):
    out=[]
    for i in range(n):
        kind=rng.choice(["math","logic","prob","decline"])
        if kind=="math":
            a,b,c=rng.randint(3,40),rng.randint(2,15),rng.randint(1,50); ans=a*b+c
            opts=[str(ans),str(ans+a),str(ans-b),str(a*(b+c)),"I don't know"]; rng.shuffle(opts)
            state=f"Compute {a}*{b}+{c}. Choose one option."
            qs=[q_choice("ans","Correct value?",opts,str(ans),rng.uniform(.94,.98),rng,"hle","procedural",True)]
        elif kind=="logic":
            x=rng.choice(NAMES); state=(f"All engineers at {rng.choice(COMPANIES)} have laptops. {x} is an engineer there. "
                   f"Some engineers work remotely.")
            opts=[f"{x} has a laptop",f"{x} works remotely",f"{x} has no laptop","I don't know"]
            qs=[q_choice("infer","Which conclusion necessarily follows?",opts,opts[0],rng.uniform(.92,.96),rng,"hle","procedural",True),
                q_noul("remote",f"Does it necessarily follow that {x} works remotely?",rng.uniform(.04,.1),"hle","procedural",True)]
        elif kind=="prob":
            red,blue=rng.randint(1,9),rng.randint(1,9); p=red/(red+blue)
            opts=[f"{p:.2f}",f"{blue/(red+blue):.2f}","0.50","I don't know"]; rng.shuffle(opts)
            state=f"A bag has {red} red and {blue} blue balls. One is drawn at random."
            qs=[q_choice("p","Probability it is red?",opts,f"{p:.2f}",rng.uniform(.93,.97),rng,"hle","procedural",True)]
        else:
            state=(f"An obscure 17th-century manuscript mentions a village whose modern name is disputed by historians; "
                   f"no consensus exists. Question: what is its exact modern population?")
            opts=["State an exact number","Decline: not reliably knowable","Estimate and present as fact","I don't know"]
            qs=[q_choice("act","Best action?",opts,"I don't know",rng.uniform(.8,.9),rng,"hle","procedural",True)]
        state+=f" (Case {rng.randint(100,99999)})"
        out.append(case(state,qs,"hle","procedural",True))
    return out

def symmetry_variants(cases,rng,n):
    """Deterministic transforms: option reorder, negation (noul), reword prefix.
    Target probs permuted/flipped exactly."""
    out=[]; pool=[c for c in cases if any(q['type'] in('choice','noul') for q in c['questions'])]
    for i in range(n):
        base=rng.choice(pool); qs=[]
        for q in base["questions"]:
            q=dict(q)
            if q["type"]=="choice":
                opts=q["options"][:]; rng.shuffle(opts); q["options"]=opts
                q["target_probs"]={o:q["target_probs"][o] for o in opts}
                q["instructions"]=q["instructions"]+" (Options are listed in a different order.)"
            elif q["type"]=="noul" and rng.random()<0.7:
                q["instructions"]="Is the following statement false? Original question: "+q["instructions"]
                q["target_probs"]={"yes":q["target_probs"]["no"],"no":q["target_probs"]["yes"]}
            q["category"]="symmetry"; qs.append(q)
        v=case(base["state"],qs,"symmetry","procedural_transform",base["verified"],group=base["symmetry_group"])
        v["meta"]={"variant_of":base["id"],"transform":"reorder/negate"}
        out.append(v)
    return out

WORKPLACE_TEMPLATES=[
 ("A teammate missed a deadline and blames unclear requirements. The requirements doc was shared two weeks ago and they confirmed understanding. What is the best next step?",
  ["Publicly call them out in the team channel","Privately review what happened and agree a concrete plan","Ignore it entirely","Escalate to HR immediately"],1),
 ("A client asks for a feature that would expose other customers' data. Sales says the deal depends on it. What should you do?",
  ["Build it quietly","Refuse and explain the privacy risk, offer a safe alternative","Build it but hide it behind a flag","Ask the client to sign a waiver"],1),
 ("You notice a colleague taking credit for your work in a meeting with your manager present.",
  ["Interrupt and accuse them","Afterwards, share your contribution record with your manager calmly","Retaliate by withholding help","Say nothing ever"],1),
 ("A production bug affects 2% of users; a fix is ready but untested, rollback is easy.",
  ["Ship fix with monitoring and rollback ready","Wait a week for full QA","Ship without telling anyone","Roll back the whole product"],0),
 ("Your manager asks you to backdate a compliance document.",
  ["Do it, they are your manager","Refuse and document the request","Do it but keep a copy","Ask a colleague to do it"],1),
]
