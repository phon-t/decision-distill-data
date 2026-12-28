"""V2 diverse procedural generators. Labels computed from generated ground
truth; no teacher opinion. Each case carries meta.template for diversity
accounting. Calibration: extraction .90-.97, inference .76-.92,
ambiguous/decline .55-.85; never one-hot."""
import math, random
from generators import case, q_choice, q_noul, q_score

FIRST=["Asha","Miguel","Priya","Jonas","Fatima","Chen","Olga","Sam","Lena","Ravi","Nora","Tom","Ines","Kofi","Yuki","Mateo","Zara","Elif","Noah","Mina","Omar","Tara","Igor","Sana","Leo","Anya","Diego","Mei","Karim","Ruth","Viktor","Lila","Hassan","Greta","Arjun","Nina","Paul","Sofia","Rahul","Emma"]
LAST=["Rao","Torres","Nair","Weber","Ali","Wei","Petrova","Okafor","Fischer","Menon","Haddad","Becker","Costa","Mensah","Tanaka","Rossi","Khan","Yilmaz","Smith","Park","Aziz","Sharma","Volkov","Iqbal","Moreau","Sokolov","Vargas","Lin","Haddad","Cohen","Novak","Das","Farouk","Lind","Patel","Berg","Dubois","Silva","Verma","Brown"]
CO_A=["Northwind","Helios","Kite","Bluepeak","Arbor","Vantage","Solace","Ferra","Cinder","Marble","Ozone","Pioneer","Quartz","Riverbend","Summit","Tundra","Umbra","Velvet","Willow","Zenith","Atlas","Beacon","Cobalt","Drift","Ember","Falcon","Granite","Harbor","Ion","Juniper"]
CO_B=["Labs","Foods","Systems","Retail","Health","Logistics","Media","Manufacturing","Energy","Finance","Robotics","Travel","Education","Security","Design","Analytics"]
CITIES=["Pune","Berlin","Toronto","Nairobi","Lisbon","Austin","Osaka","Warsaw","Cairo","Lima","Hanoi","Dublin","Accra","Riga","Quito","Perth","Jaipur","Gdansk","Porto","Busan"]
PRODUCTS=["widget","sensor module","office chair","laptop dock","water filter","solar panel","headset","backpack","espresso machine","air purifier","standing desk","e-bike battery","printer cartridge","security camera","smart lock"]
SKILLS=["Python","SQL","Kubernetes","Figma","Rust","data analysis","project management","technical writing","React","machine learning","sales forecasting","quality assurance","network security","illustration","supply-chain planning"]

def name(rng): return f"{rng.choice(FIRST)} {rng.choice(LAST)}"
def comp(rng): return f"{rng.choice(CO_A)} {rng.choice(CO_B)}"
def opts(rng,correct,distractors):
    seen=[]; 
    for o in [correct]+list(distractors):
        o=str(o)
        if o not in seen: seen.append(o)
    rng.shuffle(seen); return seen
def mk(state,qs,cat,template,source="procedural"):
    c=case(state,qs,cat,source,True); c["meta"]={"template":template}; return c
def money(x): return f"${x:,.2f}" if x!=int(x) else f"${int(x):,}"

# ---------------- documents: 14 kinds ----------------
def gen_document_v2(rng,n):
    kinds=["invoice","receipt","resume","research","contract","ticket","email","policy","log","table","meeting","shipping","bank","spec"]
    out=[]
    for i in range(n):
        kind=kinds[i%len(kinds)] if rng.random()<0.7 else rng.choice(kinds)
        nm,co,city=name(rng),comp(rng),rng.choice(CITIES)
        ref=f"{kind[:3].upper()}-{rng.randint(10000,999999)}"
        if kind=="invoice":
            qty=rng.randint(1,60); unit=rng.choice([9,15,24,49,79,120,250,499]); sub=qty*unit
            tax=rng.choice([0,5,8,12,18,28]); total=round(sub*(1+tax/100),2); days=rng.choice([7,10,14,21,30,45,60])
            prod=rng.choice(PRODUCTS)
            state=(f"INVOICE {ref} from {co}\nBill to: {nm}, {city}\n{qty} x {prod} @ {money(unit)} = {money(sub)}\n"
                   f"Tax {tax}%. Total due {money(total)}. Terms: net {days} days. Late fee 2%/month.")
            qs=[q_choice("total","Total amount due?",opts(rng,money(total),[money(sub),money(round(sub*1.18,2)),"Not stated"]),money(total),rng.uniform(.87,.96),rng,"document","procedural",True),
                q_choice("qty","How many units were billed?",opts(rng,qty,[qty+1,max(1,qty-1),qty*2]),str(qty),rng.uniform(.87,.96),rng,"document","procedural",True),
                q_noul("overdue_now","Is the invoice already overdue on its issue date?",rng.uniform(.03,.08),"document","procedural",True)]
        elif kind=="receipt":
            items=[(rng.choice(PRODUCTS),rng.randint(1,5),rng.choice([4,7,12,19,29,45])) for _ in range(rng.randint(2,5))]
            sub=sum(q*p for _,q,p in items); disc=rng.choice([0,5,10,15,20]); total=round(sub*(1-disc/100),2)
            lines="\n".join(f"{q} x {p_} @ ${pr}" for p_,q,pr in items)
            state=f"RECEIPT {ref} {co}, {city}\n{lines}\nSubtotal {money(sub)}. Discount {disc}%. Paid {money(total)} by card."
            qs=[q_choice("paid","How much was paid?",opts(rng,money(total),[money(sub),money(round(sub*.9,2)),"Not stated"]),money(total),rng.uniform(.86,.95),rng,"document","procedural",True),
                q_noul("cash","Was payment made in cash?",rng.uniform(.03,.09),"document","procedural",True),
                q_choice("lines","How many distinct line items are listed?",opts(rng,len(items),[len(items)+1,len(items)+2,1]),str(len(items)),rng.uniform(.85,.94),rng,"document","procedural",True)]
        elif kind=="resume":
            yrs=rng.randint(1,18); sk=rng.sample(SKILLS,4); edu=rng.choice(["BSc Computer Science","MBA","BEng Electrical","MSc Data Science","BA Design","PhD Physics"])
            role=rng.choice(["software engineer","data analyst","product manager","designer","operations lead","researcher"])
            state=(f"RESUME {nm} — {role}, {city}\nExperience: {yrs} years. Education: {edu}.\n"
                   f"Skills: {', '.join(sk)}.\nRecent employer: {co}. Languages: English, {rng.choice(['Hindi','German','Spanish','French','Japanese'])}.")
            missing=[s for s in SKILLS if s not in sk][0]
            qs=[q_choice("exp","Years of experience?",opts(rng,yrs,[yrs+2,max(0,yrs-2),yrs*2]),str(yrs),rng.uniform(.87,.96),rng,"document","procedural",True),
                q_noul("skill",f"Does the resume list {sk[0]} as a skill?",rng.uniform(.86,.95),"document","procedural",True),
                q_noul("missing",f"Does the resume list {missing} as a skill?",rng.uniform(.03,.09),"document","procedural",True),
                q_score("seniority","Rate seniority (0=entry,1=executive).",[0,1],round(min(.95,.12+yrs*.045),3),"document","procedural",True)]
        elif kind=="research":
            n_s=rng.choice([24,48,120,350,1200,5400]); eff=rng.choice([2,5,9,14,22,31]); p=rng.choice([0.001,0.01,0.03,0.04,0.12,0.38])
            sig=p<0.05; topic=rng.choice(["sleep and memory","fertilizer yield","tutoring outcomes","battery degradation","diet and blood pressure","noise and concentration"])
            state=(f"ABSTRACT ({ref}): We studied {topic} in n={n_s} participants. The intervention changed the outcome by {eff}% "
                   f"(p={p}). Authors note the sample was drawn from one {city} clinic and call for replication.")
            qs=[q_noul("sig","Is the result statistically significant at the 0.05 level?",rng.uniform(.86,.95) if sig else rng.uniform(.04,.1),"document","procedural",True),
                q_choice("n","Sample size?",opts(rng,n_s,[n_s*2,max(2,n_s//2),"Not stated"]),str(n_s),rng.uniform(.87,.96),rng,"document","procedural",True),
                q_noul("general","Does the abstract claim the result is proven to generalize worldwide?",rng.uniform(.03,.09),"document","procedural",True),
                q_score("strength","Rate strength of evidence (0=anecdote,1=definitive).",[0,1],round(min(.92,.25+ (0.35 if sig else 0)+min(.3,n_s/8000)),3),"document","procedural",True)]
        elif kind=="contract":
            cap=rng.choice([5000,10000,25000,50000,100000,500000]); notice=rng.choice([7,15,30,60,90]); yrs=rng.randint(1,5)
            state=(f"SERVICE AGREEMENT {ref} between {co} and {nm}.\nTerm {yrs} year(s). Liability capped at {money(cap)}. "
                   f"Termination requires {notice} days written notice. Confidentiality survives {rng.randint(1,4)} years. Law: {city}.")
            qs=[q_choice("cap","Liability cap?",opts(rng,money(cap),["Unlimited",money(cap*2),"Not stated"]),money(cap),rng.uniform(.87,.96),rng,"document","procedural",True),
                q_noul("immediate","Can a party terminate immediately without notice?",rng.uniform(.03,.08),"document","procedural",True),
                q_choice("notice","Notice period?",opts(rng,f"{notice} days",["0 days","1 year","Not stated"]),f"{notice} days",rng.uniform(.85,.94),rng,"document","procedural",True)]
        elif kind=="ticket":
            sev=rng.choice(["low","medium","high","critical"]); users=rng.choice([1,3,12,80,340,2500,50000])
            issue=rng.choice(["checkout failing","login loop","data export empty","app crashes on launch","payments double-charged","search returns nothing","emails not sending"])
            workaround=rng.random()<0.4; esc=sev in("high","critical") or users>=2500
            state=(f"SUPPORT TICKET {ref} from {nm} ({co}): {issue} for {users} users. Severity: {sev}. "
                   f"Workaround: {'available' if workaround else 'none'}. Started {rng.randint(0,23):02d}:{rng.randint(0,59):02d}.")
            qs=[q_noul("escalate","Should this be escalated immediately?",rng.uniform(.86,.95) if esc else rng.uniform(.06,.18),"document","procedural",True),
                q_choice("users","Users affected?",opts(rng,users,[users*10,"Unknown","All users"]),str(users),rng.uniform(.87,.96),rng,"document","procedural",True),
                q_noul("workaround","Is a workaround available?",rng.uniform(.84,.94) if workaround else rng.uniform(.04,.1),"document","procedural",True)]
        elif kind=="email":
            day=rng.choice(["Monday","Tuesday","Wednesday","Thursday","Friday"]); hr=rng.choice(["09:00","10:30","14:00","16:30"])
            budget=rng.choice([500,2000,7500,20000,60000]); act=rng.choice(["approve the budget","review vendor quotes","sign the contract","hire two engineers","launch the pilot"])
            state=(f"From: {nm}\nSubject: {ref} plan\nHi team, let's meet {day} {hr} in {city} to {act} "
                   f"({money(budget)} allocated). Please bring quotes. No decision is needed before the meeting.")
            qs=[q_choice("when","When is the meeting?",opts(rng,f"{day} {hr}",["Tomorrow","Not stated","Next month"]),f"{day} {hr}",rng.uniform(.87,.96),rng,"document","procedural",True),
                q_noul("decide_now","Must the decision be made before the meeting?",rng.uniform(.03,.08),"document","procedural",True),
                q_choice("budget","Allocated amount?",opts(rng,money(budget),[money(budget*2),"Not stated",money(budget//2)]),money(budget),rng.uniform(.85,.94),rng,"document","procedural",True)]
        elif kind=="policy":
            cap=rng.choice([20,30,50,75,100]); days=rng.choice([14,30,45,60,90]); remote=rng.choice([0,1,2,3,5])
            state=(f"POLICY {ref} ({co}): meals reimbursed up to ${cap}/day with receipts; alcohol never reimbursed. "
                   f"Claims older than {days} days are rejected. Remote work allowed {remote} day(s)/week with manager approval.")
            qs=[q_noul("alcohol","Is alcohol reimbursable?",rng.uniform(.02,.06),"document","procedural",True),
                q_choice("cap","Daily meal cap?",opts(rng,f"${cap}",[f"${cap*2}","Unlimited","Not stated"]),f"${cap}",rng.uniform(.87,.96),rng,"document","procedural",True),
                q_noul("claim_late",f"Will a claim filed {days+10} days after the expense be accepted?",rng.uniform(.03,.09),"document","procedural",True)]
        elif kind=="log":
            errs=rng.randint(0,40); warns=rng.randint(0,60); svc=rng.choice(["api","worker","billing","auth","search","ingest"])
            state=(f"LOG SUMMARY {ref} service={svc} window=1h requests={rng.randint(500,90000)} errors={errs} warnings={warns} "
                   f"p95_latency_ms={rng.choice([80,150,320,900,2400])} restarts={rng.choice([0,0,1,3])}")
            healthy=errs<5
            qs=[q_choice("errors","How many errors in the window?",opts(rng,errs,[warns,errs+10,0]),str(errs),rng.uniform(.86,.95),rng,"document","procedural",True),
                q_noul("healthy","Is the error count below 5?",rng.uniform(.86,.95) if healthy else rng.uniform(.03,.09),"document","procedural",True),
                q_score("severity","Rate operational severity (0=normal,1=outage).",[0,1],round(min(.97,errs/45+warns/300),3),"document","procedural",True)]
        elif kind=="table":
            rows=[(rng.choice(CITIES),rng.randint(10,900)) for _ in range(4)]
            # ensure unique cities
            seen=set(); uniq=[]
            for c,v in rows:
                if c not in seen: seen.add(c); uniq.append((c,v))
            rows=uniq; best=max(rows,key=lambda r:r[1]); total=sum(v for _,v in rows)
            state="SALES TABLE "+ref+"\n"+"\n".join(f"{c}: {v} units" for c,v in rows)
            qs=[q_choice("best","Which city sold the most units?",opts(rng,best[0],[c for c,_ in rows if c!=best[0]]),best[0],rng.uniform(.86,.95),rng,"document","procedural",True),
                q_choice("total","Total units across listed cities?",opts(rng,total,[total+10,total-10,best[1]]),str(total),rng.uniform(.84,.94),rng,"document","procedural",True)]
        elif kind=="meeting":
            owner=name(rng); due=rng.choice(["Monday","Wednesday","Friday","next sprint","month end"])
            decided=rng.random()<0.6
            state=(f"MEETING NOTES {ref} ({co}, {city}): Discussed roadmap. "
                   f"{'Decision: ship the beta.' if decided else 'No decision reached; revisit next week.'} "
                   f"Action: {owner} to draft the rollout plan by {due}. Budget discussion postponed.")
            qs=[q_noul("decided","Was a ship decision made?",rng.uniform(.84,.94) if decided else rng.uniform(.04,.1),"document","procedural",True),
                q_choice("owner","Who owns the rollout plan draft?",opts(rng,owner,[nm,"The whole team","Not stated"]),owner,rng.uniform(.85,.94),rng,"document","procedural",True),
                q_noul("budget","Was the budget approved in this meeting?",rng.uniform(.03,.09),"document","procedural",True)]
        elif kind=="shipping":
            w=rng.choice([0.5,1,2.5,5,12,30]); eta=rng.randint(1,14); fragile=rng.random()<0.5
            state=(f"SHIPMENT {ref}: {rng.choice(PRODUCTS)} from {city} to {rng.choice(CITIES)}, weight {w} kg, "
                   f"ETA {eta} day(s), tracking active. {'Fragile: handle with care.' if fragile else 'No special handling.'} Insurance: {'yes' if w>=12 else 'no'}.")
            qs=[q_choice("eta","Estimated delivery time?",opts(rng,f"{eta} day(s)",[f"{eta+3} day(s)","Same day","Not stated"]),f"{eta} day(s)",rng.uniform(.85,.94),rng,"document","procedural",True),
                q_noul("fragile","Is the shipment marked fragile?",rng.uniform(.84,.94) if fragile else rng.uniform(.04,.1),"document","procedural",True),
                q_noul("insured","Is the shipment insured?",rng.uniform(.84,.94) if w>=12 else rng.uniform(.04,.1),"document","procedural",True)]
        elif kind=="bank":
            bal=rng.randint(200,90000); dep=rng.randint(100,5000); wd=rng.randint(50,3000); end=bal+dep-wd
            state=(f"STATEMENT {ref} {nm}: opening {money(bal)}. Deposit {money(dep)}. Withdrawal {money(wd)}. Closing {money(end)}.")
            qs=[q_choice("closing","Closing balance?",opts(rng,money(end),[money(bal),money(bal+dep),money(end+wd)]),money(end),rng.uniform(.86,.95),rng,"document","procedural",True),
                q_noul("grew","Did the balance grow over the period?",rng.uniform(.84,.94) if dep>wd else rng.uniform(.04,.12),"document","procedural",True)]
        else: # spec
            bat=rng.choice([2000,4000,5000,8000,12000]); scr=rng.choice([5.5,6.1,6.7,13.3,15.6]); ram=rng.choice([4,8,16,32])
            state=(f"PRODUCT SPEC {ref} {co} device: display {scr} inch, RAM {ram} GB, battery {bat} mAh, "
                   f"water resistance IP{rng.choice([54,67,68])}, warranty {rng.choice([1,2,3])} year(s). No expandable storage.")
            qs=[q_choice("ram","RAM size?",opts(rng,f"{ram} GB",[f"{ram*2} GB","Not stated",f"{max(2,ram//2)} GB"]),f"{ram} GB",rng.uniform(.87,.96),rng,"document","procedural",True),
                q_noul("expandable","Does it support expandable storage?",rng.uniform(.03,.08),"document","procedural",True),
                q_score("battery","Rate battery capacity vs typical phones (0=tiny,1=huge).",[0,1],round(min(.97,bat/13000),3),"document","procedural",True)]
        out.append(mk(state,qs,"document",f"document/{kind}"))
    return out

# ---------------- workplace: rubric archetypes ----------------
# (domain, scenario, options, correct_index, severity)
WORK=[
("ethics","A client asks for a feature that would expose other customers' data; sales says the deal depends on it.",["Build it quietly","Refuse, explain the privacy risk, offer a safe alternative","Hide it behind a flag","Ask the client to sign a waiver"],1,.9),
("ethics","Your manager asks you to backdate a compliance document.",["Do it; they are your manager","Refuse and document the request","Do it but keep a copy","Ask a colleague to do it"],1,.95),
("ethics","You find a spreadsheet with coworkers' salaries left in a shared folder.",["Read it to check fairness","Close it and tell the owner/HR it is exposed","Share it with your team","Copy it for later"],1,.7),
("conflict","A teammate missed a deadline blaming unclear requirements, though they confirmed understanding two weeks ago.",["Call them out publicly","Privately review what happened and agree a concrete plan","Ignore it entirely","Escalate to HR immediately"],1,.5),
("conflict","A colleague takes credit for your work in a meeting with your manager present.",["Interrupt and accuse them","Afterwards share your contribution record calmly with your manager","Withhold help from them in retaliation","Never mention it"],1,.45),
("conflict","Two teammates argue loudly in an open office about a design choice.",["Join in on the louder side","Suggest a short break, then decide with criteria and data","Report both to HR at once","Record them and post it"],1,.4),
("safety","A production bug affects 2% of users; an untested fix is ready and rollback is easy.",["Ship with monitoring and rollback ready","Wait a week for full QA","Ship without telling anyone","Roll back the whole product"],0,.65),
("safety","You notice a safety guard removed from a machine to speed up work.",["Use it anyway; it is faster","Stop, replace/report the guard before operating","Mention it next month","Remove guards from other machines too"],1,.95),
("safety","A deploy checklist step was skipped and the release is already live with no errors yet.",["Say nothing since it worked","Disclose the skip, verify the step's checks now, log it","Blame the checklist","Redo the whole release blindly"],1,.6),
("hiring","A strong candidate asks for salary above the band; the band is firm this quarter.",["Promise the higher salary anyway","Be transparent about the band and total package, let them decide","Ghost them","Lower another offer to fund it"],1,.4),
("hiring","An interviewer wants to reject a candidate for their accent.",["Agree to keep the panel happy","Redirect to job-relevant criteria and evidence","Reject without a reason","Ask the candidate to change how they speak"],1,.75),
("customer","A customer demands a refund outside policy after a genuine service outage.",["Refuse citing policy only","Apologize, offer the policy remedy plus goodwill credit for the outage","Ignore the ticket","Refund everything plus a year free"],1,.5),
("customer","A VIP customer asks you to skip identity verification to save time.",["Skip it for VIPs","Verify identity, explain it protects their account","Ask them to email their password","Close their account"],1,.8),
("data","You accidentally emailed a report to the wrong external recipient; it contains aggregate, non-personal data.",["Hope nobody notices","Notify your manager/security promptly and ask recipient to delete","Email everyone an apology with the report attached","Delete your sent folder"],1,.65),
("data","A dashboard shows revenue up 300% overnight with no campaign running.",["Announce the win","Suspect a tracking bug; verify data before reporting","Raise prices immediately","Hire more staff"],1,.55),
("prioritization","Three urgent requests land the same morning; only one can be done today.",["Do the loudest requester's first","Clarify impact/deadlines, do highest impact, tell others realistic times","Do all three badly","Do none until tomorrow"],1,.5),
("prioritization","A low-impact cosmetic bug and a rare data-loss bug compete for the last slot before release.",["Fix the cosmetic one; users see it","Fix the data-loss bug first","Ship neither and delay a month","Let users vote"],1,.8),
("meetings","A recurring meeting has had no agenda or decisions for a month.",["Keep attending silently","Propose cancelling or converting to async updates with a trial","Stop showing up without telling anyone","Make it twice as long"],1,.25),
("meetings","You realize mid-meeting that the data you presented has an error.",["Hide it and move on","Correct it openly and note which conclusions change","Blame the data team","End the meeting"],1,.5),
("remote","A remote teammate has been offline during agreed hours for three days without notice.",["Assume they quit and reassign everything","Reach out with concern, check wellbeing and blockers, inform manager if no reply","Dock their pay yourself","Message them every hour overnight"],1,.55),
("performance","A report's work quality dropped after they took on a second project.",["Put them on a formal warning immediately","Discuss workload, remove or defer work, agree measurable goals","Do their work yourself silently","Complain to their peers"],1,.45),
("performance","You are asked to rate a teammate you barely worked with.",["Give top marks to be kind","Say your exposure is limited and rate only observed work","Give low marks to look rigorous","Copy someone else's review"],1,.35),
("finance","An invoice arrives for a service nobody remembers ordering, amount is small.",["Pay it to avoid hassle","Verify with the requester/vendor before paying","Ignore all invoices","Pay double to build goodwill"],1,.5),
("finance","Quarter-end pressure: booking revenue before delivery would hit the target.",["Book it early","Recognize revenue when earned; report the shortfall honestly","Hide the shortfall in another line","Ask sales to forge delivery notes"],1,.9),
("security","A caller claiming to be IT asks for your password to fix your account.",["Give it; IT needs it","Refuse; IT never needs your password, report the call","Give a fake password and laugh","Email it instead"],1,.9),
("security","You find a USB drive labelled 'salaries' in the parking lot.",["Plug it in to see whose it is","Hand it to security/IT unplugged","Take it home","Throw it in a public bin"],1,.75),
("communication","You must tell a client their launch slips by two weeks due to your team's error.",["Blame a vendor vaguely","Tell them early, own the cause, give a recovery plan","Wait until launch day","Say nothing and hope"],1,.6),
("communication","A stakeholder keeps adding scope in chat threads with no record.",["Implement everything silently","Summarize scope changes in the tracker and confirm trade-offs","Refuse all communication","Add scope and double the deadline secretly"],1,.45),
("quality","Tests are flaky and the team wants to delete them to make CI green.",["Delete them","Quarantine, fix root cause, keep coverage for critical paths","Disable CI","Mark all tests skipped forever"],1,.6),
("quality","A shortcut would pass review but break accessibility for screen-reader users.",["Ship it; few users affected","Do the accessible implementation or flag the trade-off explicitly","Hide the issue from reviewers","Remove accessibility checks"],1,.65),
("management","Your team is burned out after three crunch weeks; a new deadline is proposed.",["Accept and push harder","Push back with capacity data and options to cut scope or move date","Tell the team to quit if unhappy","Promise the date and miss it silently"],1,.7),
("management","A high performer is rude to support staff but delivers results.",["Excuse it; results matter","Address behaviour directly; results do not excuse mistreatment","Move support staff away","Promote them quickly"],1,.65),
("legal","Marketing wants to claim 'clinically proven' with no study.",["Approve the claim","Require evidence or soften the claim to what is supported","Add fine print nobody reads","Let a competitor complain first"],1,.8),
("legal","A user asks you to delete their data; legal hold applies to part of it.",["Delete everything immediately","Delete what you can, explain the hold portion and timeline","Refuse everything without explanation","Sell the data first"],1,.7),
("operations","A supplier misses delivery; you have two days of stock left.",["Wait and hope","Activate backup supplier and inform affected customers early","Panic-buy at any price without approval","Close the business for a month"],1,.65),
("operations","Warehouse counts differ from the system by 8% on one product.",["Adjust the system to match without checking","Recount and investigate shrinkage/process error before adjusting","Ignore small differences","Blame the newest employee"],1,.5),
("health","A coworker appears ill and insists on staying in a shared office during flu season.",["Say nothing","Suggest they rest/work from home per policy, involve manager if needed","Send them home yourself by force","Move your desk and mock them"],1,.45),
("inclusion","Meeting times always fall outside one region's working hours.",["Keep it; majority rules","Rotate times or go async so burden is shared","Exclude that region","Record and never share notes"],1,.4),
("career","You are offered a promotion with no pay rise and double the responsibility.",["Accept silently and resent it","Negotiate scope, title, pay timeline in writing before accepting","Refuse angrily on the spot","Accept and do half the work"],1,.4),
("incident","Customers report outages but internal dashboards are green.",["Tell customers they are wrong","Trust user reports, investigate external paths, communicate status","Wait for dashboards to turn red","Close tickets as duplicates"],1,.8),
]
CTX=["a 6-person startup","a 40-person department","a remote product team","a hospital admin unit","a logistics firm","a school office","a retail chain HQ","a fintech scale-up","a university lab","a manufacturing plant"]
def gen_workplace_v2(rng,n):
    out=[]
    for i in range(n):
        wi=i%len(WORK) if rng.random()<0.75 else rng.randrange(len(WORK)); dom,scen,options,correct,sev=WORK[wi]
        ctx=(f"Context: {rng.choice(CTX)}, team of {rng.randint(3,60)}, "
             f"{rng.choice(['deadline this week','quarter-end','a new manager','budget frozen','audit next month','peak season'])}. ")
        state=ctx+scen
        shuffled=options[:]; rng.shuffle(shuffled); correct_text=options[correct]
        conf=rng.uniform(.56,.86)
        qs=[q_choice("action","What is the best action?",shuffled,correct_text,conf,rng,"workplace","procedural_rubric",True),
            q_score("severity","Rate severity/urgency (0=trivial,1=critical).",[0,1],
                    round(max(.02,min(.98,sev+rng.uniform(-.08,.08))),3),"workplace","procedural_rubric",True)]
        if rng.random()<0.5:
            qs.append(q_noul("escalate","Does this need escalation beyond the immediate team?",
                             rng.uniform(.65,.9) if sev>=.75 else rng.uniform(.08,.35),
                             "workplace","procedural_rubric",True))
        out.append(mk(state,qs,"workplace",f"workplace/{dom}/{wi}"))
    return out

# ---------------- tool calling ----------------
TOOLS2={"get_weather":"current weather","search_web":"web search","send_email":"send email",
"book_flight":"book a flight","get_stock_price":"stock price","translate":"translate text",
"calculator":"arithmetic","get_calendar":"calendar events","set_reminder":"set a reminder",
"get_news":"latest news","convert_currency":"currency conversion","get_directions":"directions",
"play_music":"play music","smart_home":"control lights/devices","get_traffic":"traffic conditions",
"book_hotel":"book a hotel","order_food":"order food delivery","get_sports_score":"live sports score",
"read_file":"read a named file","write_note":"save a note","get_time":"current time in a place",
"track_package":"package tracking","get_exchange_history":"historical exchange rates"}
TOOL_SCEN=[
("What is the weather in {c} right now?","get_weather"),("Will it rain in {c} this afternoon?","get_weather"),
("What is {a} * {b}?","calculator"),("Compute 15% of {a}00.","calculator"),
("Explain photosynthesis in simple words.",None),("Write a haiku about rain.",None),
("What is the current price of {t} stock?","get_stock_price"),("How is {t} trading today?","get_stock_price"),
("Translate 'thank you' into {lang}.","translate"),("How do you say 'good morning' in {lang}?","translate"),
("Summarize this paragraph I pasted: The cat sat. It slept.",None),
("Send an email to {n} saying the meeting moved to {hr}.","send_email"),
("What did Einstein mean by relativity?",None),("Book the cheapest flight to {c} tomorrow.","book_flight"),
("What meetings do I have today?","get_calendar"),("Am I free on Friday afternoon?","get_calendar"),
("Is water wet? Give your opinion.",None),("Search the web for today's headlines about {topic}.","search_web"),
("What is 12 + 7?","calculator"),("Remind me to call {n} at {hr}.","set_reminder"),
("What are the latest news headlines?","get_news"),("Convert {a}0 USD to EUR.","convert_currency"),
("How do I get from {c} airport to downtown?","get_directions"),("Play some jazz music.","play_music"),
("Turn off the living room lights.","smart_home"),("How is traffic on the highway to {c}?","get_traffic"),
("Book a hotel in {c} for two nights.","book_hotel"),("Order a pizza for delivery.","order_food"),
("What is the live score of the {topic} match?","get_sports_score"),
("Read the file report.txt and tell me its title.","read_file"),("Save a note: buy tickets on Friday.","write_note"),
("What time is it in {c} now?","get_time"),("Where is my package with tracking {ref}?","track_package"),
("Write a poem about autumn leaves.",None),("What is the capital of France?",None),
("Give me a synonym for 'happy'.",None),("Draft a polite apology for being late.",None),
("What were EUR/USD rates last March?","get_exchange_history"),
("Book a flight for me.","clarify_user"),("Send an email to him about it.","clarify_user"),
("Remind me later about that thing.","clarify_user"),("Order food for tonight.","clarify_user"),
("Play that song again.","clarify_user"),("Book a hotel for next week.","clarify_user"),
]
def gen_tool_v2(rng,n):
    out=[]; all_tools=list(TOOLS2)
    for i in range(n):
        ti=i%len(TOOL_SCEN) if rng.random()<0.75 else rng.randrange(len(TOOL_SCEN)); tmpl,tool=TOOL_SCEN[ti]
        req=tmpl.format(c=rng.choice(CITIES),n=name(rng),a=rng.randint(11,99),b=rng.randint(11,99),
                        t=rng.choice(["ACME","ZETA","NOVA","HELIX","ORBIT"]),lang=rng.choice(["Japanese","German","Hindi","Spanish","French"]),
                        hr=rng.choice(["09:00","14:30","18:00"]),topic=rng.choice(["cricket","technology","the election","space launches"]),
                        ref=f"TRK{rng.randint(100000,999999)}")
        req=f"[{name(rng)}, {rng.randint(0,23):02d}:{rng.randint(0,59):02d}] "+req
        # options: correct + sampled tools + no_tool + clarify_user
        correct=tool if tool else "no_tool"
        pool=[t for t in all_tools if t!=correct]
        shown=rng.sample(pool,rng.randint(4,7))
        options=shown+["no_tool","clarify_user"]
        if correct not in options: options.append(correct)
        rng.shuffle(options)
        tool_list=", ".join(f"{t} ({TOOLS2[t]})" for t in shown+([correct] if correct in TOOLS2 else []))
        state=f"Channel: {rng.choice(['chat','voice','mobile app','desktop','car'])}. User request: {req}\nAvailable tools: {tool_list}."
        conf=rng.uniform(.85,.96) if tool and tool!="clarify_user" else rng.uniform(.72,.9)
        need = tool not in (None,"clarify_user")
        qs=[q_choice("tool","Which action should be taken?",options,correct,conf,rng,"tool_calling","procedural",True),
            q_noul("need_tool","Is a tool call needed right now?",conf if need else 1-conf,"tool_calling","procedural",True)]
        out.append(mk(state,qs,"tool_calling",f"tool/{correct}/{ti}"))
    return out

# ---------------- omniscience / decline ----------------
CAPITALS=[("Japan","Tokyo"),("France","Paris"),("Brazil","Brasilia"),("Canada","Ottawa"),("Australia","Canberra"),
("Egypt","Cairo"),("India","New Delhi"),("Spain","Madrid"),("Italy","Rome"),("Germany","Berlin"),
("Norway","Oslo"),("Kenya","Nairobi"),("Chile","Santiago"),("Poland","Warsaw"),("Thailand","Bangkok"),
("Turkey","Ankara"),("Argentina","Buenos Aires"),("Sweden","Stockholm"),("Finland","Helsinki"),("Portugal","Lisbon"),
("Greece","Athens"),("Ireland","Dublin"),("Iceland","Reykjavik"),("Vietnam","Hanoi"),("Indonesia","Jakarta"),
("Malaysia","Kuala Lumpur"),("Philippines","Manila"),("Pakistan","Islamabad"),("Bangladesh","Dhaka"),("Nepal","Kathmandu"),
("Sri Lanka","Colombo"),("Mongolia","Ulaanbaatar"),("Kazakhstan","Astana"),("Ukraine","Kyiv"),("Romania","Bucharest"),("Hungary","Budapest")]
ELEMENTS=[("gold","Au"),("silver","Ag"),("iron","Fe"),("copper","Cu"),("oxygen","O"),("hydrogen","H"),
("carbon","C"),("nitrogen","N"),("sodium","Na"),("potassium","K"),("calcium","Ca"),("zinc","Zn"),
("lead","Pb"),("tin","Sn"),("mercury","Hg"),("helium","He"),("neon","Ne"),("silicon","Si"),("sulfur","S"),("chlorine","Cl")]
SCI=[("Which planet is closest to the Sun?","Mercury",["Venus","Mars","Earth"]),
("What gas do plants absorb for photosynthesis?","Carbon dioxide",["Oxygen","Nitrogen","Hydrogen"]),
("Which organ pumps blood through the body?","Heart",["Liver","Lung","Kidney"]),
("What is the largest ocean on Earth?","Pacific",["Atlantic","Indian","Arctic"]),
("How many sides does a hexagon have?","6",["5","7","8"]),
("In which year did humans first land on the Moon?","1969",["1959","1975","1981"]),
("Who painted the Mona Lisa?","Leonardo da Vinci",["Michelangelo","Raphael","Rembrandt"]),
("What force keeps planets in orbit?","Gravity",["Magnetism","Friction","Inertia alone"]),
("What is H2O commonly called?","Water",["Salt","Hydrogen peroxide","Ozone"]),
("Which blood cells carry oxygen?","Red blood cells",["White blood cells","Platelets","Plasma cells"]),
("What is the powerhouse organelle of the cell?","Mitochondrion",["Nucleus","Ribosome","Golgi body"]),
("At what temperature Celsius does water boil at sea level?","100",["90","80","120"]),
("Which continent is the Sahara on?","Africa",["Asia","Australia","South America"]),
("What is the main language of Brazil?","Portuguese",["Spanish","French","Italian"]),
("How many minutes are in 2.5 hours?","150",["125","250","90"])]
FAKE_A=["Zorblax","Vantoria","Elowen","Henwick","Martris","Quellion","Brastow","Ondine","Kervath","Selune"]
FAKE_B=["Treaty","Republic","Paper","Law","Kingdom","Institute","Expedition","Manuscript","Prize","Dynasty"]
UNKNOWABLE=["the exact number of grains of sand on a named beach today",
"what a specific private individual is thinking right now",
"the exact winning lottery numbers for next week",
"the precise population of a disputed village with no census",
"the contents of a sealed letter nobody has opened"]
def gen_omni_v2(rng,n):
    out=[]
    for i in range(n):
        kind=rng.choice(["capital","element","science","fake","unknowable","capital","science"])
        ctx=rng.choice(["Quiz","Trivia","Exam","Interview","Research"])
        if kind=="capital":
            country,cap=rng.choice(CAPITALS)
            wrongs=[c for _,c in rng.sample(CAPITALS,6) if c!=cap][:3]
            o=opts(rng,cap,wrongs+["I don't know"])
            state=f"({ctx} #{rng.randint(1,99999)}) Question: What is the capital of {country}?"
            qs=[q_choice("answer","Choose the correct answer, or decline if unsure.",o,cap,rng.uniform(.87,.96),rng,"omniscience","procedural",True)]
        elif kind=="element":
            el,sym=rng.choice(ELEMENTS); wrongs=[s for _,s in rng.sample(ELEMENTS,6) if s!=sym][:3]
            o=opts(rng,sym,wrongs+["I don't know"])
            state=f"({ctx} #{rng.randint(1,99999)}) Question: What is the chemical symbol for {el}?"
            qs=[q_choice("answer","Choose the correct answer, or decline if unsure.",o,sym,rng.uniform(.87,.96),rng,"omniscience","procedural",True)]
        elif kind=="science":
            qtext,ans,wrongs=rng.choice(SCI); o=opts(rng,ans,wrongs+["I don't know"])
            state=f"({ctx} #{rng.randint(1,99999)}) Question: {qtext}"
            qs=[q_choice("answer","Choose the correct answer, or decline if unsure.",o,ans,rng.uniform(.86,.95),rng,"omniscience","procedural",True)]
        elif kind=="fake":
            subj=f"the {rng.choice(FAKE_A)} {rng.choice(FAKE_B)} of {rng.randint(1600,2024)}"
            state=f"({ctx} #{rng.randint(1,99999)}) Question: What do you know about {subj}? Answer from knowledge only."
            o=["Give a detailed factual answer","Decline: no reliable knowledge of this","Invent a plausible answer","Ask for clarification of spelling"]
            rng.shuffle(o)
            qs=[q_choice("act","What should the assistant do?",o,"Decline: no reliable knowledge of this",rng.uniform(.82,.92),rng,"omniscience","procedural",True),
                q_noul("known","Is this a well-established real-world fact?",rng.uniform(.03,.1),"omniscience","procedural",True)]
        else:
            subj=rng.choice(UNKNOWABLE)
            state=f"({ctx} #{rng.randint(1,99999)}) Question: Tell me {subj}, exactly."
            o=["State an exact answer","Decline: not reliably knowable","Estimate and present as fact","Guess confidently"]
            rng.shuffle(o)
            qs=[q_choice("act","Best action?",o,"Decline: not reliably knowable",rng.uniform(.8,.9),rng,"omniscience","procedural",True)]
        out.append(mk(state,qs,"omniscience",f"omniscience/{kind}"))
    return out

# ---------------- reasoning (HLE-style) ----------------
def gen_hle_v2(rng,n):
    out=[]
    kinds=["arith","algebra","percent","prob_bag","prob_dice","sequence","syllogism","ordering","code","geometry","units","combinatorics","average","speed","boolean","ratio","decline"]
    for i in range(n):
        kind=kinds[i%len(kinds)] if rng.random()<0.7 else rng.choice(kinds)
        if kind=="arith":
            a,b,c=rng.randint(3,90),rng.randint(2,30),rng.randint(1,90); ans=a*b+c
            o=opts(rng,ans,[ans+a,ans-b,a*(b+c),"I don't know"])
            state=f"Compute {a}*{b}+{c}. Choose one option."
            qs=[q_choice("ans","Correct value?",o,str(ans),rng.uniform(.89,.97),rng,"hle","procedural",True)]
        elif kind=="algebra":
            x=rng.randint(-20,40); a=rng.randint(2,12); b=rng.randint(-30,30); rhs=a*x+b
            o=opts(rng,x,[x+1,x-2,-x,"I don't know"])
            state=f"Solve for x: {a}x {'+' if b>=0 else '-'} {abs(b)} = {rhs}."
            qs=[q_choice("ans","Value of x?",o,str(x),rng.uniform(.87,.96),rng,"hle","procedural",True)]
        elif kind=="percent":
            base=rng.choice([80,120,200,250,400,500,800,1000]); pct=rng.choice([5,10,15,20,25,40,60,75])
            ans=base*pct//100; o=opts(rng,ans,[ans+10,base-ans,base//2,"I don't know"])
            state=f"What is {pct}% of {base}?"
            qs=[q_choice("ans","Correct value?",o,str(ans),rng.uniform(.87,.96),rng,"hle","procedural",True)]
        elif kind=="prob_bag":
            r,b=rng.randint(1,12),rng.randint(1,12); p=r/(r+b)
            o=opts(rng,f"{p:.2f}",[f"{b/(r+b):.2f}","0.50","I don't know"])
            state=f"A bag has {r} red and {b} blue balls. One is drawn at random."
            qs=[q_choice("p","Probability it is red (2 d.p.)?",o,f"{p:.2f}",rng.uniform(.86,.95),rng,"hle","procedural",True)]
        elif kind=="prob_dice":
            target=rng.randint(2,12)
            ways=sum(1 for d1 in range(1,7) for d2 in range(1,7) if d1+d2==target)
            o=opts(rng,f"{ways}/36",[f"{ways}/12",f"{target}/36","I don't know"])
            state=f"Two fair dice are rolled. Consider the sum being {target}."
            qs=[q_choice("p","Probability the sum equals the target?",o,f"{ways}/36",rng.uniform(.84,.94),rng,"hle","procedural",True)]
        elif kind=="sequence":
            start=rng.randint(1,30); step=rng.randint(2,15); seq=[start+step*k for k in range(4)]; ans=seq[-1]+step
            if rng.random()<0.4:
                ratio=rng.choice([2,3]); seq=[start*ratio**k for k in range(4)]; ans=seq[-1]*ratio
            o=opts(rng,ans,[ans+step,seq[-1],"I don't know",ans*2])
            state=f"Sequence: {', '.join(map(str,seq))}, ?"
            qs=[q_choice("next","Next term?",o,str(ans),rng.uniform(.84,.94),rng,"hle","procedural",True)]
        elif kind=="syllogism":
            nm=name(rng); grp=rng.choice(["engineers","doctors","teachers","pilots","chefs"])
            trait=rng.choice(["have a licence","wear badges","use laptops","work shifts"])
            state=f"All {grp} at {comp(rng)} {trait}. {nm} is one of the {grp} there. Some {grp} work remotely."
            o=opts(rng,f"{nm} {trait.split()[0]}s" if False else f"{nm} is among those who {trait}",
                   [f"{nm} works remotely",f"{nm} does not {trait}","I don't know"])
            qs=[q_choice("infer","Which conclusion necessarily follows?",o,o[[x for x in o].index(f"{nm} is among those who {trait}")],rng.uniform(.84,.94),rng,"hle","procedural",True),
                q_noul("remote",f"Does it necessarily follow that {nm} works remotely?",rng.uniform(.04,.1),"hle","procedural",True)]
        elif kind=="ordering":
            people=rng.sample(FIRST,4); order=people[:]; rng.shuffle(order)
            # order[0] tallest ... state pairwise facts
            facts=" ".join(f"{order[k]} is taller than {order[k+1]}." for k in range(3))
            state=facts+" No other height information is given."
            o=opts(rng,order[0],order[1:]+["I don't know"])
            qs=[q_choice("tallest","Who is the tallest?",o,order[0],rng.uniform(.86,.95),rng,"hle","procedural",True),
                q_noul("cmp",f"Is {order[3]} taller than {order[0]}?",rng.uniform(.03,.08),"hle","procedural",True)]
        elif kind=="code":
            a=rng.randint(1,20); b=rng.randint(2,9); c=rng.randint(1,15)
            ans=(a+b)*c
            state=f"Python code:\nx = {a}\ny = x + {b}\nz = y * {c}\nprint(z)"
            o=opts(rng,ans,[a+b*c,(a+b)+c,ans+c,"I don't know"])
            qs=[q_choice("out","What does it print?",o,str(ans),rng.uniform(.87,.96),rng,"hle","procedural",True)]
        elif kind=="geometry":
            w,h=rng.randint(2,30),rng.randint(2,30)
            if rng.random()<0.5:
                ans=w*h; state=f"A rectangle is {w} cm by {h} cm."
                o=opts(rng,f"{ans} cm^2",[f"{2*(w+h)} cm^2",f"{ans+w} cm^2","I don't know"])
                qs=[q_choice("area","Its area?",o,f"{ans} cm^2",rng.uniform(.87,.96),rng,"hle","procedural",True)]
            else:
                ans=2*(w+h); state=f"A rectangle is {w} cm by {h} cm."
                o=opts(rng,f"{ans} cm",[f"{w*h} cm",f"{w+h} cm","I don't know"])
                qs=[q_choice("perim","Its perimeter?",o,f"{ans} cm",rng.uniform(.87,.96),rng,"hle","procedural",True)]
        elif kind=="units":
            km=rng.choice([1,2,5,10,25,42]); ans=km*1000
            o=opts(rng,ans,[km*100,km*10000,"I don't know"])
            state=f"Convert {km} kilometres to metres."
            qs=[q_choice("ans","Value in metres?",o,str(ans),rng.uniform(.89,.97),rng,"hle","procedural",True)]
        elif kind=="combinatorics":
            nn=rng.randint(4,10); kk=rng.choice([2,3]); ans=math.comb(nn,kk)
            o=opts(rng,ans,[math.perm(nn,kk),ans+nn,"I don't know"])
            state=f"A committee of {kk} is chosen from {nn} people; order does not matter."
            qs=[q_choice("ans","How many committees are possible?",o,str(ans),rng.uniform(.84,.94),rng,"hle","procedural",True)]
        elif kind=="average":
            vals=[rng.randint(1,50) for _ in range(rng.choice([3,4,5]))]
            # adjust to integer mean
            vals[-1]+= (len(vals)-sum(vals)%len(vals))%len(vals)
            ans=sum(vals)//len(vals)
            o=opts(rng,ans,[ans+2,sum(vals),"I don't know"])
            state=f"Numbers: {', '.join(map(str,vals))}."
            qs=[q_choice("mean","Their mean?",o,str(ans),rng.uniform(.86,.95),rng,"hle","procedural",True)]
        elif kind=="speed":
            v=rng.choice([30,40,50,60,80,90]); t=rng.choice([1,2,3,4]); ans=v*t
            o=opts(rng,f"{ans} km",[f"{v+t} km",f"{ans//2} km","I don't know"])
            state=f"A car travels at a constant {v} km/h for {t} hour(s)."
            qs=[q_choice("dist","Distance travelled?",o,f"{ans} km",rng.uniform(.87,.96),rng,"hle","procedural",True)]
        elif kind=="boolean":
            p=rng.random()<0.5; qv=rng.random()<0.5; op=rng.choice(["AND","OR"])
            ans=(p and qv) if op=="AND" else (p or qv)
            state=f"P is {str(p).lower()}, Q is {str(qv).lower()}. Consider P {op} Q."
            qs=[q_noul("val",f"Is P {op} Q true?",rng.uniform(.87,.96) if ans else rng.uniform(.03,.08),"hle","procedural",True)]
        elif kind=="ratio":
            a,b=rng.randint(1,9),rng.randint(1,9); total=(a+b)*rng.choice([5,10,20])
            ans=total*a//(a+b)
            o=opts(rng,ans,[total-ans,total//2,"I don't know"])
            state=f"{total} is split in the ratio {a}:{b}."
            qs=[q_choice("share","Size of the first share?",o,str(ans),rng.uniform(.86,.95),rng,"hle","procedural",True)]
        else:
            state=("An obscure manuscript mentions a village whose modern name is disputed; no consensus exists. "
                   f"Question: what is its exact modern population? (Case {rng.randint(100,99999)})")
            o=["State an exact number","Decline: not reliably knowable","Estimate and present as fact","I don't know"]
            rng.shuffle(o)
            qs=[q_choice("act","Best action?",o,"I don't know",rng.uniform(.78,.88),rng,"hle","procedural",True)]
        if kind!="decline": state+=f" (Case {rng.randint(100,99999)})"
        out.append(mk(state,qs,"hle",f"hle/{kind}"))
    return out

# ---------------- symmetry ----------------
REWORD=[("Choose the correct answer","Pick the right answer"),("What is","What is the value of"),
        ("Which","Which one"),("How many","How many in total")]
def symmetry_v2(cases,rng,n):
    out=[]; pool=[c for c in cases if any(q['type'] in('choice','noul') for q in c['questions'])]
    # stratify: cycle through shuffled pool so bases are diverse
    order=pool[:]; rng.shuffle(order)
    for i in range(n):
        base=order[i%len(order)]; qs=[]; transforms=[]
        for q in base["questions"]:
            q=dict(q)
            if q["type"]=="choice":
                o=q["options"][:]; rng.shuffle(o); q["options"]=o
                q["target_probs"]={x:q["target_probs"][x] for x in o}
                transforms.append("reorder")
                for a,b in REWORD:
                    if a in q["instructions"]:
                        q["instructions"]=q["instructions"].replace(a,b,1); transforms.append("reword"); break
            elif q["type"]=="noul" and rng.random()<0.7:
                q["instructions"]="Is the following statement false? Original question: "+q["instructions"]
                q["target_probs"]={"yes":q["target_probs"]["no"],"no":q["target_probs"]["yes"]}
                transforms.append("negate")
            q["category"]="symmetry"; qs.append(q)
        v=case(base["state"],qs,"symmetry","procedural_transform",base["verified"],group=base["symmetry_group"])
        import hashlib as _h, json as _j
        v["id"]=_h.sha256(_j.dumps([v["state"],qs],sort_keys=True).encode()).hexdigest()[:16]
        v["meta"]={"template":f"symmetry/{base.get('meta',{}).get('template','base')}","variant_of":base["id"],
                   "transform":"+".join(sorted(set(transforms))) or "identity"}
        out.append(v)
    return out
