"""Run outside the Academy: python analytics_lab.py --case worked --run first."""
import argparse
import csv
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import html
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent

def read_case(source):
    with source.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["record_id", "date", "region", "units", "amount"]:
            raise ValueError("Unexpected columns: use the supplied source and dictionary.")
        raw = list(reader)
    known, clean, log = {}, [], []
    for line, row in enumerate(raw, 2):
        key = row.get("record_id", "")
        if not key or None in row or any(v is None for v in row.values()):
            raise ValueError("Malformed row or missing identity at source line " + str(line))
        signature = tuple(row.values())
        if key in known:
            if signature != known[key]:
                raise ValueError("Conflicting identity " + key + ": stop; do not silently choose a row.")
            log.append({"line": line, "record_id": key, "decision": "exact duplicate"})
            continue
        known[key] = signature
        reason = None
        try:
            if not re.fullmatch(r"2026-04-[0-9]{2}", row["date"]):
                raise ValueError("unconfirmed date")
            date.fromisoformat(row["date"])
            if row["region"] not in {"North", "South", "East"}:
                raise ValueError("unrecognised region")
            if not re.fullmatch(r"-?[0-9]+", row["units"]):
                raise ValueError("invalid units")
            units = int(row["units"])
            if abs(units) > 1_000_000:
                raise ValueError("outside classroom unit range")
            amount = Decimal(row["amount"])
            if not amount.is_finite() or abs(amount) > 1_000_000 or amount != amount.quantize(Decimal("0.01")):
                raise ValueError("invalid two-decimal amount")
            if (units > 0 and amount < 0) or (units < 0 and amount > 0) or (units == 0 and amount != 0):
                raise ValueError("units/amount sign conflict")
            clean.append({"record_id": key, "date": row["date"], "region": row["region"],
                          "units": units, "amount_cents": int(amount * 100)})
        except (ValueError, InvalidOperation) as error:
            reason = str(error) if row["amount"] else "unknown amount"
        if reason:
            log.append({"line": line, "record_id": key, "decision": "quarantine", "reason": reason})
    if len(clean) + len(log) != len(raw):
        raise AssertionError("Input reconciliation failed.")
    return raw, clean, log

def summarize(clean):
    groups = {}
    for row in clean:
        g = groups.setdefault(row["region"], {"rows": 0, "units": 0, "amount_cents": 0})
        g["rows"] += 1
        g["units"] += row["units"]
        g["amount_cents"] += row["amount_cents"]
    for g in groups.values():
        ratio = Decimal(g["amount_cents"]) / 100 / g["units"] if g["units"] else None
        g["amount_per_unit"] = str(ratio.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) if ratio is not None else None
    return dict(sorted(groups.items()))

def chart(groups):
    # Net bars in these fixtures are nonnegative. Other populations need a signed axis.
    maximum = max([g["amount_cents"] / 100 for g in groups.values()] + [1])
    if any(g["amount_cents"] < 0 for g in groups.values()):
        raise ValueError("This chart template needs a signed-axis design for a negative group.")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="380" viewBox="0 0 800 380" role="img" aria-labelledby="t d">',
           '<title id="t">Accepted April activity by region, ZAR</title><desc id="d">Zero-baseline comparison of fictional accepted records. Quarantined records are excluded. Revenue is not profit.</desc>',
           '<rect width="800" height="380" fill="#f7f7f5"/><g font-family="Arial,sans-serif" fill="#202426">',
           '<text x="32" y="35" font-size="23">Accepted April activity by region (ZAR)</text>',
           '<text x="32" y="62" font-size="14">Fictional records · zero baseline · exclusions remain unresolved</text>']
    for i, (name, g) in enumerate(groups.items()):
        y = 100 + 70 * i
        value = g["amount_cents"] / 100
        width = value / maximum * 470
        svg.append(f'<text x="32" y="{y+24}" font-size="17">{html.escape(name)}</text><rect x="140" y="{y}" width="{width:.3f}" height="35" fill="#9a5b00"/><text x="{155+width:.3f}" y="{y+24}" font-size="17">{value:.2f}</text>')
    svg.append('<path d="M140 85 V310" stroke="#202426"/><text x="140" y="332">0</text><text x="32" y="365" font-size="14">Source: supplied CSV + policy v1.0.0. No profit, completeness or demand claim.</text></g></svg>')
    return "".join(svg)

def run(case, run_name):
    if case not in {"worked", "independent", "difficult"} or not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", run_name):
        raise ValueError("Choose a supplied case and a simple new run name.")
    source = ROOT / "data" / ("analytics-" + case + ".csv")
    raw, clean, log = read_case(source)  # Failures happen before creating output.
    groups = summarize(clean)
    output = ROOT / "outputs" / "analytics" / run_name
    output.mkdir(parents=True, exist_ok=False)
    with (output / "cleaned.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["record_id", "date", "region", "units", "amount_cents"])
        writer.writeheader()
        writer.writerows(clean)
    result = {"source": source.name, "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
              "raw_rows": len(raw), "accepted_rows": len(clean), "decision_log": log,
              "groups": groups, "total_units": sum(x["units"] for x in clean),
              "total_cents": sum(x["amount_cents"] for x in clean),
              "boundary": "Accepted fictional merchandise activity; unknown exclusions prevent a complete-period profit or demand claim."}
    assert sum(g["amount_cents"] for g in groups.values()) == result["total_cents"]
    (output / "profile-and-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (output / "chart.svg").write_text(chart(groups), encoding="utf-8")
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=["worked", "independent", "difficult"], default="worked")
    parser.add_argument("--run", default="first")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.case, args.run), indent=2))
    except (ValueError, FileExistsError) as error:
        parser.exit(1, str(error) + "\nChoose a new --run name for a rerun; preserve raw data.\n")
