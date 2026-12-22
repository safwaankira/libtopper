# package: pendulum
import pendulum

def solve(text):
    return pendulum.parse(text, strict=False, day_first=True)
