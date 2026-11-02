"""Bounded function checks and factual short-answer comparison.

Contracts are authored content, frozen into assessment snapshots. They are not
learner-supplied code, a general interpreter, or a professional-skills verdict.
"""
import ast
from decimal import Decimal, InvalidOperation
import json
import math
import re

_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,49}$")
_NUMBER = re.compile(r"^[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)?(?:\.\d+)?$")


def _literal(value, depth=0):
    if depth > 5:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) in (int, float):
        return abs(value) <= 1_000_000 and math.isfinite(value)
    if isinstance(value, str):
        return len(value) <= 200
    if isinstance(value, list):
        return len(value) <= 30 and all(_literal(x, depth + 1) for x in value)
    if isinstance(value, dict):
        return len(value) <= 20 and all(isinstance(k, str) and len(k) <= 50 and _literal(v, depth + 1) for k, v in value.items())
    return False


def validate_contract(contract):
    if not isinstance(contract, dict) or contract.get("version") != 2:
        raise ValueError("A function contract requires version 2.")
    name, parameters = contract.get("function_name"), contract.get("parameters")
    if not isinstance(name, str) or not _IDENTIFIER.fullmatch(name):
        raise ValueError("Invalid exercise function name.")
    if not isinstance(parameters, list) or not 1 <= len(parameters) <= 6 or any(not isinstance(x, str) or not _IDENTIFIER.fullmatch(x) for x in parameters) or len(set(parameters)) != len(parameters):
        raise ValueError("Invalid function parameters.")
    cases = contract.get("cases")
    if not isinstance(cases, list) or not 3 <= len(cases) <= 5:
        raise ValueError("Function checks require three to five changed-input cases.")
    for case in cases:
        if not isinstance(case, dict) or not isinstance(case.get("args"), list) or len(case["args"]) != len(parameters) or "expected" not in case or not _literal(case["args"]) or not _literal(case["expected"]):
            raise ValueError("Invalid function check input or return value.")
    if len({json.dumps(c["args"], sort_keys=True) for c in cases}) != len(cases):
        raise ValueError("Function checks must use distinct inputs.")
    if len({json.dumps(c["expected"], sort_keys=True) for c in cases}) < 2:
        raise ValueError("Function checks must distinguish a constant answer.")
    return contract


def public_metadata(metadata):
    public = dict(metadata)
    if "function_contract" in public:
        contract = public["function_contract"]
        public["function_contract"] = {k: v for k, v in contract.items() if k != "cases"}
        public["function_contract"]["sample"] = contract["cases"][0]
        public["function_contract"]["check_count"] = len(contract["cases"])
    return public


def same_value(actual, expected):
    if type(expected) is bool:
        return type(actual) is bool and actual == expected
    if type(expected) in (int, float):
        return type(actual) in (int, float) and abs(actual) <= 1_000_000 and math.isfinite(actual) and math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9)
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(same_value(a, e) for a, e in zip(actual, expected))
    if isinstance(expected, dict):
        return isinstance(actual, dict) and set(actual) == set(expected) and all(same_value(actual[k], v) for k, v in expected.items())
    return type(actual) is type(expected) and actual == expected


def grade_python(answer, metadata, runner):
    if len(answer.encode("utf-8")) > 4_000:
        return False, "", "Code is too long for this exercise (maximum 4,000 bytes)."
    contract = metadata.get("function_contract")
    if contract is None:
        ran, output = runner(answer)
        return ran and output.strip() == metadata["expected_output"].strip(), output, "Your code produced the expected result." if ran else output
    validate_contract(contract)
    try:
        tree = ast.parse(answer)
    except SyntaxError as error:
        return False, "", f"SyntaxError on line {error.lineno}: {error.msg}"
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == contract["function_name"]]
    if len(functions) != 1:
        return False, "", "Define the named function. Return its result; printing a sample answer does not solve changed inputs."
    args = functions[0].args
    if args.vararg or args.kwarg or args.kwonlyargs or args.defaults or len(args.posonlyargs) + len(args.args) != len(contract["parameters"]):
        return False, "", "Use the stated positional function parameters without defaults."
    if any(not isinstance(n, ast.FunctionDef) and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)) for n in tree.body):
        return False, "", "Submit function definitions only. Keep calculations inside the function and return the result."
    sample_output = ""
    for number, case in enumerate(contract["cases"], 1):
        call = contract["function_name"] + "(" + ", ".join(repr(x) for x in case["args"]) + ")"
        ran, output = runner(answer + "\nprint([" + call + "])")
        if not ran:
            return False, output, "Function check stopped: " + output
        try:
            wrapped = ast.literal_eval(output)
            if not isinstance(wrapped, list) or len(wrapped) != 1:
                raise ValueError()
            actual = wrapped[0]
        except (ValueError, SyntaxError, MemoryError, RecursionError):
            return False, output, "Return one value from the function; remove print statements from your submitted code."
        if number == 1:
            sample_output = str(actual)
        if not same_value(actual, case["expected"]):
            return False, sample_output, f"Changed-input check {number} did not match. Inspect the stated rule and boundary cases; do not return a fixed sample value."
    return True, sample_output, f"Your function passed {len(contract['cases'])} different input checks. This checks the stated bounded behaviour."


def matches_short_answer(answer, metadata):
    normalized = " ".join(answer.strip().casefold().split())
    accepted = metadata.get("accepted_answers", [])
    if normalized in {" ".join(x.strip().casefold().split()) for x in accepted}:
        return True
    allow_percent = metadata.get("allow_percent", False) or any("%" in x for x in accepted)
    def number(value):
        if not isinstance(value, str) or len(value) > 200:
            return None
        value = value.strip()
        if value.endswith("%") and allow_percent:
            value = value[:-1].strip()
        if not value or not _NUMBER.fullmatch(value) or value in {"+", "-", ".", "+.", "-."}:
            return None
        try:
            result = Decimal(value.replace(",", ""))
            return result if result.is_finite() else None
        except InvalidOperation:
            return None
    candidate = number(answer)
    if candidate is None:
        return False
    targets = [n for value in accepted if (n := number(value)) is not None]
    try:
        tolerance = Decimal(str(metadata.get("numeric_tolerance", "0")))
    except InvalidOperation:
        return False
    return tolerance.is_finite() and 0 <= tolerance <= 1 and any(abs(candidate - target) <= tolerance for target in targets)


def current_assessment_scores(connection, passed_only=True):
    versions = {r["id"]: json.loads(r["metadata_json"] or "{}").get("bank_version", 1) for r in connection.execute("SELECT id,metadata_json FROM assessments")}
    scores = {}
    query = "SELECT assessment_id,score,passed,assessment_snapshot_json FROM assessment_attempts WHERE status='submitted'"
    for row in connection.execute(query):
        if passed_only and not row["passed"]:
            continue
        snapshot = json.loads(row["assessment_snapshot_json"] or "{}")
        if snapshot.get("bank_version", 1) < versions.get(row["assessment_id"], 1):
            continue
        scores[row["assessment_id"]] = max(scores.get(row["assessment_id"], 0), row["score"])
    return scores
