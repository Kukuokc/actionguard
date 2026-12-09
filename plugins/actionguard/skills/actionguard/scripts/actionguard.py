#!/usr/bin/env python3
"""Local ActionGuard host adapter. No network calls or experiment execution."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sys

from actionguard_core import analyze, validate_compiled, cost

ADAPTER_VERSION = "0.1.0"
MAX_BYTES = 1024 * 1024


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field: " + key)
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("Non-finite JSON number: " + value)


def decode(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)


def read_text(path):
    if path == "-":
        content = sys.stdin.buffer.read(MAX_BYTES + 1)
    else:
        with Path(path).open("rb") as stream:
            content = stream.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise ValueError("Each input must be at most 1 MiB.")
    return content.decode("utf-8-sig")


def amount(value, label):
    if type(value) not in (str, int, float):
        raise ValueError(label + " must be a nonnegative number or decimal string.")
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(label + " must be a valid decimal.")
    if not number.is_finite() or number < 0 or number > Decimal("1e18"):
        raise ValueError(label + " must be finite and between 0 and 1e18.")
    if number.as_tuple().exponent < -12:
        raise ValueError(label + " must have at most 12 decimal places.")
    return number


def validate_request(request):
    if not isinstance(request, dict) or set(request) != {"draft", "state", "remaining"}:
        raise ValueError("Request must contain exactly draft, state, remaining.")
    if not isinstance(request["draft"], str):
        raise ValueError("draft must be a string.")
    state = request["state"]
    if not isinstance(state, dict):
        raise ValueError("state must be a JSON object.")
    for field in ("setup_cost", "repeat_cost_per_condition", "budget"):
        if field not in state:
            raise ValueError("Missing state." + field)
        amount(state[field], "state." + field)
    amount(request["remaining"], "remaining")
    for field in ("candidate_interventions", "candidate_mechanisms"):
        rows = state.get(field)
        if not isinstance(rows, list) or len(rows) > 1000:
            raise ValueError(field + " must be an array with at most 1000 entries.")
        if field == "candidate_interventions" and not rows:
            raise ValueError("candidate_interventions cannot be empty.")
        seen = set()
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip():
                raise ValueError(field + " entries need nonempty string IDs.")
            if row["id"] in seen:
                raise ValueError("Duplicate ID in " + field + ": " + row["id"])
            seen.add(row["id"])
            if field == "candidate_interventions":
                if "one_time_cost" not in row:
                    raise ValueError("Missing one_time_cost for " + row["id"])
                amount(row["one_time_cost"], "one_time_cost")
                if "aliases" in row and (not isinstance(row["aliases"], list) or not all(isinstance(v, str) and v.strip() for v in row["aliases"])):
                    raise ValueError("aliases must be an array of nonempty strings.")
                for key in ("name", "intervention_name"):
                    if key in row and not isinstance(row[key], str):
                        raise ValueError(key + " must be a string.")
    ids = {row["id"] for row in state["candidate_interventions"]}
    for row in state["candidate_mechanisms"]:
        if "associated_intervention_id" in row and (not isinstance(row["associated_intervention_id"], str) or row["associated_intervention_id"] not in ids):
            raise ValueError("A mechanism association references an unknown intervention.")
    return request


def envelope(operation, result, request):
    ready = result.get("status") == "validated" if operation == "validate" else result.get("decision") == "skip"
    response = {"adapter": "actionguard-codex", "adapter_version": ADAPTER_VERSION,
                "operation": operation, "ready_for_execution": ready, "result": result}
    response["available_budget"] = str(min(amount(request["state"]["budget"], "budget"), amount(request["remaining"], "remaining")))
    action = result.get("action", {})
    arms, n = action.get("arms"), action.get("n")
    if isinstance(arms, list) and len(arms) == 1 and isinstance(arms[0], str) and type(n) is int and 2 <= n <= 10 and any(row["id"] == arms[0] for row in request["state"]["candidate_interventions"]):
        response["cost"] = str(cost(request["state"], action))
    return response


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("check", "validate"))
    parser.add_argument("--request", required=True, help="Request JSON path, or - for stdin")
    parser.add_argument("--compiled", help="Compiled action JSON path for validate")
    args = parser.parse_args(argv)
    try:
        if args.operation == "validate" and (not args.compiled or args.compiled == "-"):
            raise ValueError("validate requires --compiled with a file path.")
        if args.operation == "check" and args.compiled:
            raise ValueError("--compiled only applies to validate.")
        request = validate_request(decode(read_text(args.request)))
        decision = analyze(request["draft"], request["state"], request["remaining"])
        result = decision
        if args.operation == "validate":
            raw = read_text(args.compiled)
            decode(raw)  # Reject duplicate keys and nonfinite numbers before core validation.
            result = validate_compiled(raw, decision, request["state"], request["remaining"])
        response = envelope(args.operation, result, request)
        print(json.dumps(response, ensure_ascii=False, indent=2, allow_nan=False))
        if response["ready_for_execution"]:
            return 0
        return 10 if args.operation == "check" and decision["decision"] == "compile" else 20
    except (ValueError, OSError, UnicodeError, InvalidOperation) as error:
        print(json.dumps({"adapter": "actionguard-codex", "adapter_version": ADAPTER_VERSION,
                          "operation": args.operation, "ready_for_execution": False,
                          "error": str(error)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
