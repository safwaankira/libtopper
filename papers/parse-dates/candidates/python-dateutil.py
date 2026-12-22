# package: python-dateutil
import re
from dateutil import parser

def solve(text):
    # dayfirst also flips YYYY-MM-DD in dateutil, so switch it off for ISO input
    iso = re.match(r"\d{4}-\d{2}-\d{2}", text)
    return parser.parse(text, dayfirst=not iso)
