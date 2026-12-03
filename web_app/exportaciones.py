"""Exportaciones secundarias sin alterar los resultados originales."""
from __future__ import annotations
from pathlib import Path
import csv
import re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from PIL import Image


def generar_excel(carpeta: Path) -> Path:
    """Cada cartera CSV calculada se incorpora íntegra en una hoja Excel."""
    csvs = sorted(carpeta.glob('*.csv'))
    libro = Workbook()
    libro.remove(libro.active)
    usados = set()
    for path in csvs:
        nombre = re.sub(r'[^0-9a-zA-ZáéíóúÁÉÍÓÚñÑ _-]', '_', path.stem)[:31]
        original, n = nombre, 2
        while nombre in usados:
            nombre = (original[:27] + '_' + str(n))[:31]
            n += 1
        usados.add(nombre)
        hoja = libro.create_sheet(nombre)
        with path.open('r', encoding='utf-8-sig', newline='') as archivo:
            for fila in csv.reader(archivo):
                celdas = []
                for val in fila:
                    if not val:
                        celdas.append(None)
                    elif re.fullmatch(r'-?(?:\d+\.?\d*|\.\d+)', val):
                        celdas.append(float(val))
                    elif val.lstrip().startswith(('=', '+', '-', '@')):
                        celdas.append("'" + val)  # no ejecutar fórmulas ajenas al CSV
                    else:
                        celdas.append(val)
                hoja.append(celdas)
        hoja.freeze_panes = 'A2'
        hoja.auto_filter.ref = hoja.dimensions
        for celda in hoja[1]:
            celda.fill = PatternFill('solid', fgColor='16324F')
            celda.font = Font(bold=True, color='FFFFFF')
            celda.alignment = Alignment(wrap_text=True, vertical='center')
        hoja.row_dimensions[1].height = 37
        for columna in hoja.columns:
            letra = get_column_letter(columna[0].column)
            longitud = min(48, max(13, max(len(str(c.value or '')) for c in list(columna)[:60]) + 2))
            hoja.column_dimensions[letra].width = longitud
    destino = carpeta / 'carteras_y_cantidades.xlsx'
    libro.save(destino)
    return destino


def generar_pdf(carpeta: Path) -> Path | None:
    """Compila gráficas de Matplotlib en PDF de varias páginas; no recalcula cotas."""
    imagenes = sorted(carpeta.glob('*.png'))
    if not imagenes:
        return None
    paginas = []
    try:
        for ruta in imagenes:
            with Image.open(ruta) as img:
                # Reducir imágenes de más de 2400 píxeles para PDF liviano.
                imagen = img.convert('RGB')
                imagen.thumbnail((2400, 1700), Image.Resampling.LANCZOS)
                paginas.append(imagen)
        destino = carpeta / 'laminas_perfiles_y_secciones.pdf'
        paginas[0].save(destino, 'PDF', resolution=115, save_all=True,
                        append_images=paginas[1:])
        return destino
    finally:
        for pagina in paginas:
            pagina.close()


def generar_word_tabla(archivo: Path) -> bytes:
    """Documento Word de datos (distinto de la memoria de cálculo docxtpl)."""
    from docx import Document
    from docx.shared import Cm, Pt
    from docx.enum.section import WD_ORIENT
    from io import BytesIO
    with archivo.open(encoding='utf-8-sig',newline='') as f:
        filas=list(csv.reader(f))
    if not filas:
        raise ValueError('Cartera vacía.')
    doc=Document(); sec=doc.sections[0]
    sec.orientation=WD_ORIENT.LANDSCAPE;sec.page_width=Cm(29.7);sec.page_height=Cm(21)
    doc.add_heading('Perfil Vial | Cartera de datos',0)
    doc.add_paragraph('Fuente: '+archivo.name)
    # Una tabla por bloque de hasta 8 columnas, repitiendo la identificación.
    # Conserva TODOS los valores, incluso los campos vacíos.
    columnas=len(filas[0]);inicio=1 if columnas>8 else 0
    for pos in range(inicio,columnas,7 if inicio else 8):
        inds=([0] if inicio else [])+list(range(pos,min(pos+(7 if inicio else 8),columnas)))
        if pos>inicio:doc.add_page_break()
        tabla=doc.add_table(rows=0,cols=len(inds));tabla.style='Table Grid'
        for fila in filas:
            celdas=tabla.add_row().cells
            for celda,j in zip(celdas,inds):
                celda.text=fila[j] if j<len(fila) else ''
                for p in celda.paragraphs:
                    for run in p.runs:run.font.size=Pt(8)
    b=BytesIO();doc.save(b);return b.getvalue()
