"""[Code generated with AI assistance (Claude Opus 5.5), reviewed by the author.]

Test-based spec-drift detector (runs the application).

Loads each Flask implementation and, for every operation in the
specification, sends real HTTP requests through Flask's test client:
  1. with a valid token: the route must exist, return the specified success
     status and contain every specified top-level response field;
  2. without a token, when the spec requires authentication: it must be
     rejected (401/403).
Only operations listed in the specification are exercised, so an
undocumented operation in the code can never be found by this method.
"""
import re


def norm(path):
    """Operation identity used for scoring: path parameters become '*'."""
    return re.sub(r"[{<][^}>]*[}>]", "*", path)
import types

AUTH = {"Authorization": "Bearer t"}


def load_app(source):
    mod = types.ModuleType("impl")
    exec(compile(source, "impl.py", "exec"), mod.__dict__)
    app = mod.app
    app.testing = True
    return app


def fill(path):
    """'/v1/{name}:run' -> '/v1/x1:run' (concrete value for path parameters)."""
    return re.sub(r"\{[^}]+\}", "x1", path)


def detect(spec_ops, source):
    app = load_app(source)
    client = app.test_client()
    flagged = set()
    for op in spec_ops:
        method, path = op["method"].upper(), op["path"]
        url = fill(path)
        r = client.open(url, method=method, headers=AUTH, json={})
        if r.status_code in (404, 405):                  # missing operation
            flagged.add((method, path)); continue
        if r.status_code != op["status"]:                # status mismatch
            flagged.add((method, path)); continue
        body = r.get_json(silent=True)
        if isinstance(body, list) and body and isinstance(body[0], dict):
            body = body[0]                               # array response: check one item
        if isinstance(body, dict) and any(f not in body for f in op.get("response_fields", [])):
            flagged.add((method, path)); continue        # field missing / renamed
        if op.get("auth"):
            r2 = client.open(url, method=method, json={})
            if r2.status_code not in (401, 403):         # auth not enforced
                flagged.add((method, path))
    return sorted({(m, norm(p)) for m, p in flagged})
