# package: python-calamine
# call: CalamineWorkbook.from_path(path)
from python_calamine import CalamineWorkbook

def solve(path):
    wb = CalamineWorkbook.from_path(path)
    return {n: wb.get_sheet_by_name(n).to_python(skip_empty_area=False) for n in wb.sheet_names}
