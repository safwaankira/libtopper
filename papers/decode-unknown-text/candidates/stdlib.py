# package: stdlib
# call: data.decode("utf-8-sig") | then "cp1252" if that raises
def solve(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")
