from agent_core import Tool, execute, tokens, require_rows, number
from pathlib import Path
import argparse, json


def classify(s):
    t=tokens(s["input"]["ticket"]); scores={k:len(t & set(v.split())) for k,v in {"billing":"charged charge billing refund invoice payment twice","access":"login account access password","technical":"error crash bug outage"}.items()}
    key=max(scores,key=scores.get);return {"queue":key if scores[key] else "general","scores":scores,"urgent":bool(t & {"fraud","outage","stolen"})}
def retrieve(s):
    q=tokens(s["input"]["ticket"]); rows=require_rows(s["input"],"policies",["id","text"])
    return [{"id":r["id"],"text":r["text"],"score":len(q&tokens(r["text"]))} for r in sorted(rows,key=lambda r:-len(q&tokens(r["text"]))) if q&tokens(r["text"])][:2]
def route(s):
    c=s["classify"];return {"queue":c["queue"],"human_review":c["urgent"] or c["queue"]=="billing" or not s["retrieve"]}
def draft(s):
    return {"draft":"We received your request. A specialist will review it; no refund or access change has been made.","citations":[r["id"] for r in s["retrieve"]],"routing":s["route"]}
TOOLS=[Tool("classify","Score issue category",("input",),classify),Tool("retrieve","Find policy evidence",("input",),retrieve),Tool("route","Decide escalation",("classify","retrieve"),route),Tool("draft","Produce reviewable draft",("route","retrieve"),draft)]

GOAL='Classify incoming tickets, find policy, compose a draft and identify escalation.'

ROOT=Path(__file__).resolve().parent
DEMO=json.loads((ROOT/"demo.json").read_text())
def run(case=DEMO,model=None,budget=12,planner=None):
    return execute(case,TOOLS,GOAL,model,budget,planner)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=GOAL)
    parser.add_argument("--input",type=Path)
    parser.add_argument("--model",help="Optional installed local Ollama model; no cloud calls")
    parser.add_argument("--budget",type=int,default=12)
    parser.add_argument("--out",type=Path,default=Path("output/result.json"))
    args=parser.parse_args()
    result=run(json.loads(args.input.read_text()) if args.input else DEMO,args.model,args.budget)
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    print(result["status"],"—",len(result["trace"]),"tool calls")
    raise SystemExit(0 if result["status"]=="complete" else 1)
