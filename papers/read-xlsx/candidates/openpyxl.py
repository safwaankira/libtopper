# package: openpyxl
# call: load_workbook(path, data_only=True)
from openpyxl import load_workbook

def solve(path):
    wb = load_workbook(path, data_only=True)   # data_only: values, not formulas
    return {ws.title: [list(row) for row in ws.iter_rows(min_row=1, min_col=1, values_only=True)] for ws in wb}
