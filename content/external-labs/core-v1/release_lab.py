"""Inspect actual supplied stage files; only a simulated release recommendation."""
import argparse
import csv
import hashlib
import json
from math import ceil
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parent

def read(path):
    with path.open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))

def inspect(case):
    if case not in {"worked","independent","difficult"}:
        raise ValueError("Unknown supplied release case.")
    folder=ROOT/"data"/("release-"+case)
    manifest=json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    raw,accepted,rejected=[read(folder/(name+".csv")) for name in ["raw","accepted","rejected"]]
    problems=[]
    raw_ids=[r["id"] for r in raw]
    accepted_ids=[r["id"] for r in accepted]
    rejected_ids=[r["id"] for r in rejected]
    if hashlib.sha256((folder/"raw.csv").read_bytes()).hexdigest()!=manifest["source_sha256"]:
        problems.append("source fingerprint differs")
    if len(raw_ids)!=len(set(raw_ids)) or len(accepted_ids)!=len(set(accepted_ids)) or len(rejected_ids)!=len(set(rejected_ids)):
        problems.append("duplicate stage identity")
    if set(accepted_ids)&set(rejected_ids):
        problems.append("accepted/rejected overlap")
    if set(raw_ids)!=set(accepted_ids)|set(rejected_ids):
        problems.append("stage identity loss or gain")
    if len(raw)!=len(accepted)+len(rejected):
        problems.append("row reconciliation differs")
    if manifest["source_unit"]!=manifest["model_unit"]:
        problems.append("input/model unit conflict")
    observed=read(folder/"monitor.csv")
    labelled=[r for r in observed if r["actual"]]
    if not labelled:
        problems.append("no observed outcome sample")
    error=mean(abs(float(r["predicted"])-float(r["actual"])) for r in labelled) if labelled else None
    latency=sorted(float(r["latency_ms"]) for r in observed)
    p95=latency[ceil(.95*len(latency))-1] if latency else None
    if error is None or error>2 or p95 is None or p95>300:
        problems.append("classroom monitor threshold exceeded or unavailable")
    return {"case":case,"candidate":manifest["candidate"],"raw_rows":len(raw),
            "accepted_rows":len(accepted),"rejected_rows":len(rejected),
            "observed_outcomes":len(labelled),"missing_outcomes":len(observed)-len(labelled),
            "observed_mae":error,"p95_latency_ms":p95,"problems":problems,
            "state":"hold-and-investigate" if problems else "evidence-ready-for-review",
            "rollback_target":manifest["previous_version"],"actual_deployment":False,
            "boundary":"Simulated files and six observations; counts, hashes and metrics do not establish provenance, safety, sustained reliability or human approval."}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",choices=["worked","independent","difficult"],default="worked")
    print(json.dumps(inspect(parser.parse_args().case),indent=2))
