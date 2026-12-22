# package: chardet
# call: chardet.detect(data)["encoding"]
import chardet

def solve(data):
    enc = chardet.detect(data)["encoding"] or "utf-8"
    return data.decode(enc).removeprefix("\ufeff")
