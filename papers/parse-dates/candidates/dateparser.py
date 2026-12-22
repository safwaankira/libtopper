# package: dateparser
# call: dateparser.parse(text, settings={"DATE_ORDER": "DMY"}) | use "YMD" for ISO dates, which DMY would flip
import re
import dateparser

def solve(text):
    settings = {"DATE_ORDER": "DMY"}
    if re.match(r"\d{4}-\d{2}-\d{2}", text):
        settings["DATE_ORDER"] = "YMD"        # DMY would flip ISO dates
    if text.isdigit():                        # Unix timestamps come back naive otherwise
        settings.update(TIMEZONE="UTC", TO_TIMEZONE="UTC", RETURN_AS_TIMEZONE_AWARE=True)
    return dateparser.parse(text, settings=settings)
