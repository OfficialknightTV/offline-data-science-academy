"""A complete small supervised workflow; standard library, external execution."""
import argparse
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from statistics import mean

ROOT = Path(__file__).resolve().parent

def fit(rows):
    x, y = [r["distance_km"] for r in rows], [r["elapsed_hours"] for r in rows]
    mx, my = mean(x), mean(y)
    denominator = sum((v - mx)**2 for v in x)
    if denominator == 0:
        raise ValueError("Constant training distance cannot identify this slope.")
    slope = sum((a-mx)*(b-my) for a,b in zip(x,y)) / denominator
    return {"slope": slope, "intercept": my-slope*mx, "baseline": my,
            "input_unit": "km", "target_unit": "hours", "feature": "distance_km"}

def mae(y, pred):
    if not y or len(y) != len(pred):
        raise ValueError("Align nonempty observations.")
    return mean(abs(a-b) for a,b in zip(y,pred))

def evaluate(model, rows):
    actual = [r["elapsed_hours"] for r in rows]
    predictions = [model["intercept"]+model["slope"]*r["distance_km"] for r in rows]
    return {"model_mae": mae(actual,predictions),
            "baseline_mae": mae(actual,[model["baseline"]]*len(rows)),
            "predictions": predictions, "actual": actual}

def load(source):
    with source.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len({r["record_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate record identity.")
    result = []
    previous = ""
    for row in rows:
        date.fromisoformat(row["date"])
        if row["date"] <= previous:
            raise ValueError("Preserve strictly chronological source order.")
        previous = row["date"]
        x, y = float(row["distance_km"]), float(row["elapsed_hours"])
        if not 0 <= x <= 100 or not 0 <= y <= 200:
            raise ValueError("Classroom feature/target contract failed. Check units and provenance.")
        result.append(dict(row, distance_km=x, elapsed_hours=y))
    splits = {name: [r for r in result if r["split"] == name] for name in ["train","validation","test"]}
    if any(not rows for rows in splits.values()) or sum(map(len,splits.values())) != len(result):
        raise ValueError("Unknown or empty split.")
    if max(r["date"] for r in splits["train"]) >= min(r["date"] for r in splits["validation"]) or max(r["date"] for r in splits["validation"]) >= min(r["date"] for r in splits["test"]):
        raise ValueError("Split chronology overlaps.")
    return splits

def workflow(source):
    splits = load(source)
    model = fit(splits["train"])  # Never fit transforms or coefficients on validation/test.
    validation = evaluate(model,splits["validation"])
    choice = "linear" if validation["model_mae"] < validation["baseline_mae"] else "baseline"
    test = evaluate(model,splits["test"])  # Report once after the stated selection rule.
    last = splits["train"][-1]["elapsed_hours"]
    rolling = []
    for row in splits["validation"]+splits["test"]:
        rolling.append({"record_id":row["record_id"],"prediction":last,"actual":row["elapsed_hours"]})
        last = row["elapsed_hours"]  # Only valid if this outcome arrives before the next prediction.
    return {"model":model,"split_rows":{k:len(v) for k,v in splits.items()},
            "selected_using_validation":choice,"validation":validation,"test":test,
            "rolling_one_step_forecasts":rolling,"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
            "limits":"Twelve fictional chronological observations, one feature and a selected toy model; no real deployment or generalisation claim."}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", default="first")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}",args.run):
        parser.error("Use a simple new run name.")
    result = workflow(ROOT/"data/model-observations.csv")
    output = ROOT/"outputs"/"model"/args.run
    output.mkdir(parents=True,exist_ok=False)
    (output/"experiment.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
