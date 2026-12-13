"""[Code generated with AI assistance (Claude Opus 5.5), reviewed by the author.]

Rule-based spec-drift detector (static analysis, no execution).

Parses the Flask source with Python's ast module and compares every route with
the specification operations: missing or undocumented operations, success
status code, authentication decorator and response field names.

Field names are collected from every dict literal in the returned value,
nested ones included. This is why one renamed field (`apiKey` in
fulfillment.com /users/me) is missed: the same name also appears nested.
"""
import ast
import re


def norm(path):
    """Operation identity used for scoring: path parameters become '*'."""
    return re.sub(r"[{<][^}>]*[}>]", "*", path)


def flask_to_spec(path):
    """'/v1/<name>:run' -> '/v1/{name}:run'"""
    return re.sub(r"<(?:[^:<>]+:)?([^<>]+)>", r"{\1}", path)


def _keys(node, out):
    if isinstance(node, ast.Dict):
        for k, v in zip(node.keys, node.values):
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                out.add(k.value)
            _keys(v, out)
    elif isinstance(node, ast.Call):
        for a in node.args:
            _keys(a, out)
        for kw in node.keywords:
            if kw.arg:
                out.add(kw.arg)
            _keys(kw.value, out)
    elif isinstance(node, (ast.Tuple, ast.List)):
        for e in node.elts:
            _keys(e, out)


def extract_routes(source):
    """Return {(METHOD, spec_path): {'auth': bool, 'status': int|None, 'fields': set}}."""
    routes = {}
    tree = ast.parse(source)
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef):
            continue
        paths, methods, auth = [], ["GET"], False
        for dec in fn.decorator_list:
            if isinstance(dec, ast.Call) and getattr(dec.func, "attr", None) == "route":
                paths.append(dec.args[0].value)
                for kw in dec.keywords:
                    if kw.arg == "methods":
                        methods = [e.value.upper() for e in kw.value.elts]
            elif isinstance(dec, ast.Name) and dec.id == "auth_required":
                auth = True
        if not paths:
            continue
        status, fields = None, set()
        for node in ast.walk(fn):
            if isinstance(node, ast.Return) and node.value is not None:
                v = node.value
                if isinstance(v, ast.Tuple) and len(v.elts) == 2:
                    if isinstance(v.elts[1], ast.Constant) and isinstance(v.elts[1].value, int):
                        status = v.elts[1].value
                    _keys(v.elts[0], fields)
                else:
                    status = 200 if status is None else status
                    _keys(v, fields)
        for p in paths:
            for m in methods:
                routes[(m, flask_to_spec(p))] = {"auth": auth, "status": status, "fields": fields}
    return routes


def detect(spec_ops, source):
    """Return the sorted list of [METHOD, path] operations flagged as drift."""
    routes = extract_routes(source)
    flagged = set()
    spec_keys = set()
    for op in spec_ops:
        key = (op["method"].upper(), op["path"])
        spec_keys.add(key)
        r = routes.get(key)
        if r is None:                                   # missing operation
            flagged.add(key); continue
        if r["status"] is not None and r["status"] != op["status"]:
            flagged.add(key)                            # response / status mismatch
        if bool(op.get("auth")) != r["auth"]:
            flagged.add(key)                            # security mismatch
        if any(f not in r["fields"] for f in op.get("response_fields", [])):
            flagged.add(key)                            # field missing / renamed
    for key in routes:                                  # undocumented operation
        if key not in spec_keys:
            flagged.add(key)
    return sorted({(m, norm(p)) for m, p in flagged})
