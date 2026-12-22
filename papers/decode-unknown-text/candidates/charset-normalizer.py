# package: charset-normalizer
# call: str(from_bytes(data).best())
from charset_normalizer import from_bytes

def solve(data):
    return str(from_bytes(data).best())
