import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


OUT_DIR = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
FINAL = OUT_DIR / "saitama_dei_potential_map_v0.xlsx"


def read_csv(name):
    with (OUT_DIR / name).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def append_rows(ws, rows):
    for row in rows:
        ws.append(row)


def style_table(ws, freeze=True, max_width=52):
    header_fill = PatternFill("solid", fgColor="374151")
    header_font = Font(bold=True, color="FFFFFF")
    thin = Side(style="thin", color="D1D5DB")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(vertical="center")
        cell.border = Border(bottom=Side(style="medium", color="111827"))
    if freeze:
        ws.freeze_panes = "A2"
    for col in range(1, ws.max_column + 1):
        letter = get_column_letter(col)
        width = 10
        for cell in ws[letter][: min(ws.max_row, 200)]:
            value = "" if cell.value is None else str(cell.value)
            width = max(width, min(max_width, len(value) + 2))
            cell.border = Border(bottom=thin)
        ws.column_dimensions[letter].width = width


def add_summary(wb, summary):
    ws = wb.create_sheet("Summary", 0)
    ws.sheet_view.showGridLines = False
    ws.merge_cells("A1:F1")
    ws["A1"] = "埼玉大学 ダイバーシティ科学ポテンシャルマップ Ver.0"
    ws["A1"].fill = PatternFill("solid", fgColor="1F2937")
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=16)
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 28

    rows = [
        ("母集団", f"{summary['allFaculty']}名"),
        ("詳細取得", f"{summary['detailedFaculty']}名"),
        ("抽出閾値", summary["potentialFacultyThreshold"]),
        ("ポテンシャル該当", f"{summary['potentialFaculty']}名"),
        ("教員間エッジ", summary["edges"]),
        ("収集日", summary["collectedAt"]),
        ("参照元", summary["source"]),
        ("方法", summary["method"]),
    ]
    for idx, row in enumerate(rows, start=3):
        ws.cell(idx, 1, row[0])
        ws.cell(idx, 2, row[1])
        ws.cell(idx, 1).fill = PatternFill("solid", fgColor="E5E7EB")
        ws.cell(idx, 1).font = Font(bold=True)
        ws.cell(idx, 2).alignment = Alignment(wrap_text=True, vertical="top")

    axis_rows = [("軸ID", "軸名"), *summary["axes"].items()]
    for r, row in enumerate(axis_rows, start=3):
        ws.cell(r, 4, row[0])
        ws.cell(r, 5, row[1])
    for cell in ws[3][3:5]:
        cell.fill = PatternFill("solid", fgColor="374151")
        cell.font = Font(bold=True, color="FFFFFF")

    artifact_rows = [
        ("成果物", "ファイル"),
        ("全体図 PNG", "potential_map_v0_overall_network.png"),
        ("人間・社会", "potential_map_v0_human_social.png"),
        ("自然・環境", "potential_map_v0_nature_environment.png"),
        ("学び", "potential_map_v0_learning.png"),
        ("技術と包摂", "potential_map_v0_technology_inclusion.png"),
        ("制度・政策・経済", "potential_map_v0_policy_economy.png"),
        ("共創・実装", "potential_map_v0_cocreation.png"),
    ]
    for r, row in enumerate(artifact_rows, start=13):
        ws.cell(r, 1, row[0])
        ws.cell(r, 2, row[1])
    for cell in ws[13][0:2]:
        cell.fill = PatternFill("solid", fgColor="374151")
        cell.font = Font(bold=True, color="FFFFFF")

    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 86
    ws.column_dimensions["D"].width = 24
    ws.column_dimensions["E"].width = 28
    ws.freeze_panes = "A3"


def main():
    with (OUT_DIR / "potential_map_v0_summary.json").open("r", encoding="utf-8") as f:
        summary = json.load(f)

    wb = Workbook()
    wb.remove(wb.active)
    add_summary(wb, summary)

    sheets = [
        ("FacultyConcepts", "potential_map_v0_faculty_concepts.csv"),
        ("Edges", "potential_map_v0_edges.csv"),
        ("ConceptDictionary", "potential_map_v0_concept_dictionary.csv"),
    ]
    for sheet_name, csv_name in sheets:
        ws = wb.create_sheet(sheet_name)
        ws.sheet_view.showGridLines = False
        append_rows(ws, read_csv(csv_name))
        style_table(ws)
        if ws.max_column > 0:
            ws.auto_filter.ref = ws.dimensions

    wb.save(FINAL)
    print(FINAL)


if __name__ == "__main__":
    main()
