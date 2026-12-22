# package: faust-cchardet
import cchardet

def solve(data):
    enc = cchardet.detect(data)["encoding"] or "utf-8"
    return data.decode(enc).removeprefix("\ufeff")
