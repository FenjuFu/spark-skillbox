"""Run tasks, inspect installed skills and compare controlled evaluation arms."""
import argparse
import json
import statistics
from pathlib import Path

from .core import ROOT, MockModel, SGLangModel, discover, run_agent

def parser():
    p=argparse.ArgumentParser(prog="spark-skillbox")
    p.add_argument("--backend",choices=["mock","sglang"],default="sglang")
    p.add_argument("--endpoint",default="http://127.0.0.1:30000/v1")
    p.add_argument("--model",default="spark2.6")
    p.add_argument("--workspace",type=Path,default=ROOT/"fixtures")
    p.add_argument("--skill-dir",type=Path,action="append",default=[])
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("skills")
    r=sub.add_parser("run")
    r.add_argument("task")
    r.add_argument("--no-skills",action="store_true")
    e=sub.add_parser("eval")
    e.add_argument("--tasks",type=Path,default=ROOT/"fixtures/tasks.json")
    e.add_argument("--out",type=Path)
    sub.add_parser("serve").add_argument("--port",type=int,default=8080)
    return p

def evaluate(model, tasks, workspace, roots):
    rows=[]
    for case in tasks:
        for use in (False,True):
            result=run_agent(case["task"],model,workspace,roots,use_skills=use)
            answer=result["answer"].casefold()
            passed=result["status"]=="ok" and all(x.casefold() in answer for x in case["expected"])
            rows.append({"id":case["id"],"pass":passed,**result})
    summary={}
    for use in (False,True):
        selected=[r for r in rows if r["skills_enabled"]==use]
        counts=[r["usage"]["prompt_tokens"]+r["usage"]["completion_tokens"] for r in selected if r["usage"] is not None]
        summary["skills" if use else "no_skills"]={
            "total":len(selected),"passed":sum(r["pass"] for r in selected),
            "completion_rate":sum(r["pass"] for r in selected)/len(selected) if selected else None,
            "median_latency_ms":statistics.median(r["latency_ms"] for r in selected) if selected else None,
            "mean_reported_tokens":statistics.mean(counts) if counts else None,
            "token_usage_available_rows":len(counts),
            "successful_skill_calls":sum(t["type"]=="skill" and t["ok"] for r in selected for t in r["trace"])
        }
    return {"backend":model.name,"model":model.model,"scope":"protocol-smoke-only" if model.name=="mock" else "local-model-eval",
            "summary":summary,"rows":rows}

def main():
    a=parser().parse_args()
    roots=[ROOT/"skills",*a.skill_dir]
    model=MockModel() if a.backend=="mock" else SGLangModel(a.endpoint,a.model)
    if a.command=="serve":
        from .web import serve
        serve(model,a.workspace,roots,a.port)
        return
    if a.command=="skills":
        result=discover(roots)
    elif a.command=="run":
        result=run_agent(a.task,model,a.workspace,roots,use_skills=not a.no_skills)
    else:
        result=evaluate(model,json.loads(a.tasks.read_text(encoding="utf8")),a.workspace,roots)
        if a.out:
            a.out.parent.mkdir(parents=True,exist_ok=True)
            a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        result={k:v for k,v in result.items() if k!="rows"}
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
