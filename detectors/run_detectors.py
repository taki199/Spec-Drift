"""[Code generated with AI assistance (Claude Opus 5.5), reviewed by the author.]

Run the rule-based and test-based detectors on the Pilot B dataset and score them.

Usage:  python run_detectors.py ../answer_key/cases.json
Prints TP / FP / FN, precision, recall and F1 per method and for the
combinations, counting one operation (method + path) as the unit.
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rules, tests

def score(pred, gt):
    tp = fp = fn = 0
    for p, g in zip(pred, gt):
        tp += len(p & g); fp += len(p - g); fn += len(g - p)
    pr = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
    return tp, fp, fn, pr, rc, f1

cases = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "../answer_key/cases.json"))
gt = [set(map(tuple, c["gt"])) for c in cases]
R = [set(map(tuple, rules.detect(c["spec_ops"], c["source"]))) for c in cases]
T = [set(map(tuple, tests.detect(c["spec_ops"], c["source"]))) for c in cases]
rows = {"rules": R, "tests": T,
        "rules OR tests": [a | b for a, b in zip(R, T)],
        "rules AND tests": [a & b for a, b in zip(R, T)]}
print(f"{len(cases)} implementations, {sum(len(g) for g in gt)} drifted operations")
for name, pred in rows.items():
    tp, fp, fn, pr, rc, f1 = score(pred, gt)
    print(f"{name:16s} TP {tp:3d}  FP {fp:2d}  FN {fn:2d}  precision {pr:.3f}  recall {rc:.3f}  F1 {f1:.3f}")
