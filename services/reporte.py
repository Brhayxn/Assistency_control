# archivo: services/reporte.py
# importa de: db/repositories/asistencia.py, config.py
# importado por: api/routes/asistencia.py, api/routes/sistema.py
"""
Servicio de generacion de reportes.
"""
import os
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from datetime import date, datetime
from db.repositories.asistencia import consultar, consultar_totales, consultar_todos_export
from config import ARCHIVO_DB


def obtener_reportes():
    if not os.path.exists(ARCHIVO_DB):
        return [], 0, 0, 0
    registros = consultar()
    total_hoy, total_semana, total_personas = consultar_totales()
    return registros, total_hoy, total_semana, total_personas


def exportar_excel():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Asistencia"
    hoy = date.today().strftime("%d-%m-%Y")
    ws.merge_cells("A1:C1")
    ws["A1"]           = f"Registro de Asistencia — {hoy}"
    ws["A1"].font      = Font(bold=True, size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    for col, h in enumerate(["Nombre", "Fecha", "Hora"], 1):
        cell           = ws.cell(row=2, column=col, value=h)
        cell.font      = Font(bold=True, color="FFFFFF")
        cell.fill      = PatternFill("solid", fgColor="0F172A")
        cell.alignment = Alignment(horizontal="center")
    if os.path.exists(ARCHIVO_DB):
        for i, row in enumerate(consultar_todos_export(), 3):
            for j, val in enumerate(row, 1):
                ws.cell(row=i, column=j, value=val)
    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 15
    ws.column_dimensions["C"].width = 18
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output, f"asistencia_{hoy}.xlsx"
