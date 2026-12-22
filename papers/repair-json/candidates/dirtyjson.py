# package: dirtyjson
import dirtyjson

def solve(text):
    return plain(dirtyjson.loads(text))

def plain(v):
    # dirtyjson returns its own dict/list types; convert to builtins
    if isinstance(v, dict) or hasattr(v, "items"):
        return {k: plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [plain(x) for x in v]
    return v
