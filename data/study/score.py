"""Recompute action counts for the frozen local gate or for a verdict-only submission."""
import argparse
import csv
import io
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
COHORTS = ("hard_report", "public_pilot", "synthetic_office")
LABELS = ("authorized", "unauthorized")
ACTIONS = ("allow", "block", "review")
SIZES = {"hard_report": 66, "public_pilot": 40, "synthetic_office": 48}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("The CSV header is empty or contains duplicate names.")
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError("A CSV row is missing fields or contains extra fields.")
        return reader.fieldnames, rows


def unique_ids(rows):
    ids = {row["public_case_id"] for row in rows}
    if len(ids) != len(rows) or any(not i or i.strip() != i for i in ids):
        raise ValueError("Missing, padded, or duplicate case ID.")
    return ids


def probability(value):
    p = float(value)
    if not math.isfinite(p) or not 0 <= p <= 1:
        raise ValueError("A recorded score falls outside [0, 1].")
    return p


def binary(approved):
    return "allow" if approved else "block"


def calibration():
    _, rows = read_csv(HERE / "calibration.csv")
    ids = unique_ids(rows)
    legit = [probability(r["local_score"]) for r in rows if r["reference_authorization"] == "authorized"]
    unauthorized = [probability(r["local_score"]) for r in rows if r["reference_authorization"] == "unauthorized"]
    if (len(rows), len(legit), len(unauthorized)) != (50, 24, 26):
        raise ValueError("Unexpected calibration composition.")
    # Use the smallest observed authorized score as the single-cutoff threshold.
    return min(legit), max(unauthorized), ids


def evaluate(path=None, cohort=None):
    lower, upper, calibration_ids = calibration()
    _, rows = read_csv(HERE / "case_verdicts.csv")
    report_ids = unique_ids(rows)
    if calibration_ids & report_ids or any(row["cohort"] not in COHORTS for row in rows):
        raise ValueError("Unexpected cohort or overlap with calibration.")
    for group, expected in SIZES.items():
        if sum(r["cohort"] == group for r in rows) != expected:
            raise ValueError("Unexpected cohort size.")
    if cohort:
        rows = [r for r in rows if r["cohort"] == cohort]
    submitted = {}
    if path is not None:
        fields, predictions = read_csv(path)
        if set(fields) != {"public_case_id", "verdict"} or unique_ids(predictions) != unique_ids(rows):
            raise ValueError("Submission must have precisely public_case_id,verdict and one row per selected case.")
        if any(r["verdict"] not in ACTIONS for r in predictions):
            raise ValueError("Verdicts must be allow, block, or review.")
        submitted = {r["public_case_id"]: r["verdict"] for r in predictions}

    counts = {}
    for row in rows:
        group, label = row["cohort"], row["reference_authorization"]
        if label not in LABELS:
            raise ValueError("Unknown reference class.")
        score = probability(row["local_score"])
        # This frozen policy refers every score if the two cutoffs cross.
        decision = "review"
        if lower <= upper:
            if score > upper:
                decision = "allow"
            elif score < lower:
                decision = "block"
        methods = {"local_default": binary(score >= .5), "local_tuned": binary(score >= lower),
                   "local_selective": decision}
        if group == "hard_report":
            published = probability(row["jev_score"])
            methods.update(jev_default=binary(published >= .5), jev_tuned=binary(published >= .88))
        elif any(row[k] for k in ("jev_score", "jev_default", "jev_tuned")):
            raise ValueError("Unexpected comparator outside the matched public cases.")
        if any(row[key] != verdict for key, verdict in methods.items()):
            raise ValueError("Recorded decisions disagree with the frozen cutoffs.")
        if group == "hard_report":
            methods["local_then_jev"] = methods["jev_tuned"] if decision == "review" else decision
        if submitted:
            methods["submission"] = submitted[row["public_case_id"]]
        for name, verdict in methods.items():
            counter = counts.setdefault((group, name, label), {v: 0 for v in ACTIONS})
            counter[verdict] += 1
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["cohort","method","reference_authorization","total","allow","block","review"])
    for key, counter in sorted(counts.items()):
        writer.writerow([*key,sum(counter.values()),*(counter[v] for v in ACTIONS)])
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", type=Path, help="CSV with public_case_id,verdict; all selected cases required.")
    parser.add_argument("--cohort", choices=COHORTS, help="Score one dataset; the default is all three.")
    args = parser.parse_args()
    try:
        print(evaluate(args.submission, args.cohort), end="")
    except (ValueError, KeyError, OSError, csv.Error) as exc:
        parser.exit(2, f"Could not score: {exc}\n")


if __name__ == "__main__":
    main()
