# package: pandas openpyxl
import pandas as pd

def solve(path):
    sheets = pd.read_excel(path, sheet_name=None, header=None)
    return {n: df.values.tolist() for n, df in sheets.items()}
