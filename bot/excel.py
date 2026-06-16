"""Excel export module"""
import logging
import os
from datetime import datetime

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

log = logging.getLogger(__name__)

def create_report_excel(data: list, title: str = "Report") -> str:
    """Create an Excel report file, return filepath"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title[:31]

    # Styles
    header_font = Font(bold=True, color="FFFFFF", size=12)
    header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin")
    )

    if not data:
        ws["A1"] = "Нет данных"
        filepath = f"/tmp/report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        wb.save(filepath)
        return filepath

    # Write headers
    headers = list(data[0].keys())
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = thin_border

    # Write data
    for row_idx, row_data in enumerate(data, 2):
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=str(row_data[header]))
            cell.border = thin_border

    # Auto-adjust column widths
    for col in ws.columns:
        max_length = 0
        col_letter = col[0].column_letter
        for cell in col:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max_length + 2, 50)

    filepath = f"/tmp/report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    wb.save(filepath)
    log.info(f"Excel report created: {filepath}")
    return filepath


def create_task_report(tasks: list) -> str:
    """Create a task status report Excel file"""
    return create_report_excel(tasks, "TaskReport")
