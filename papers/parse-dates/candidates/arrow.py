# package: arrow
import arrow

FORMATS = [
    "ddd, D MMM YYYY HH:mm:ss Z", "MMM D, YYYY h:mm A", "DD/MM/YYYY",
    "Do MMMM YYYY", "D MMMM YYYY", "X",
]

def solve(text):
    try:
        return arrow.get(text).datetime
    except (arrow.ParserError, ValueError):
        return arrow.get(text, FORMATS).datetime
