"""Deterministic release-route smoke verification, with no writes or network."""
import json
from pathlib import Path
from subprocess import run
import sys

ROOT=Path(__file__).resolve().parents[1]
V2=ROOT/"development/v2.0"
sys.path.insert(0,str(V2/"tools"))
from evidence_geometry import endpoint, project


def execute(tool,*args):
    return run([sys.executable,"-B",str(V2/"tools"/tool),*map(str,args)],
               cwd=ROOT,capture_output=True,text=True,timeout=12,check=True).stdout


def smoke():
    cases=V2/"cases/workflow-assurance"
    for filename,brief,expected in (
        ("scanner.json","How many inspections must a new scanner sell each year to recover its upfront purchase?","T-INVEST"),
        ("depot.json","Compare prediction errors for depot arrivals months ahead, using only observations available before each estimate.","T-ORIGIN"),
        ("field.json","Can qualified technicians cover mandatory shifts? Choose the cheapest schedule.","T-COVER"),
        ("returns-control.csv","Which case paths repeat before closure?","T-PATH"),
    ):
        flags=("--closes-at","Refund") if expected=="T-PATH" else ()
        result=json.loads(execute("apply_workflow.py",brief,cases/filename,*flags))
        assert result["route"]==expected, result
    brief="Which groups are below target?"
    source=V2/"examples/smoke.json"
    report=json.loads(execute("apply_evidence.py",brief,source,"--format","json"))
    assert [row[2:4] for row in report["result"]["records"]]==[[17,20],[19,20],[None,None]]
    assert "<svg" in execute("apply_evidence.py",brief,source,"--format","html")
    output=execute("compose_evidence.py",V2/"cases/compound-delivery/laboratory.json","--format","html")
    assert output.count("<svg")>=2
    plan=json.loads(execute("plan_visual_design.py","Investigate logging rates in a standalone dashboard"))
    assert plan["status"]=="planned" and plan["handoff_gate"]["required"] is True
    assert project(None,(0,100),(0,80)) is None and project(50,(0,100),(0,80))==40
    assert "non-scaling-stroke" in endpoint(40,8,"pin")
    refusal=run([sys.executable,"-B",str(V2/"tools/apply_evidence.py"),brief,str(ROOT/"README.md")],
                cwd=ROOT,capture_output=True,text=True,timeout=12,check=False)
    assert refusal.returncode==2 and json.loads(refusal.stdout)["status"]=="rejected"
    print("Four historical workflows, comparison and compound rendering, design gate and invalid input verified.")


if __name__=="__main__":
    smoke()
