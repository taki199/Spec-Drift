"""[Code generated with AI assistance (Claude Opus 5.5), reviewed by the author.]

Check that the detectors reproduce the predictions stored in answer_key/cases.json.

Usage:  python verify.py ../answer_key/cases.json
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rules, tests
cases = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "../answer_key/cases.json"))
for name, mod in (("rule", rules), ("test", tests)):
    bad = [c["id"] for c in cases
           if sorted(map(tuple, mod.detect(c["spec_ops"], c["source"]))) != sorted(map(tuple, c[name]))]
    print(f"{name}: {len(cases) - len(bad)}/{len(cases)} cases match the stored predictions", bad[:5])
