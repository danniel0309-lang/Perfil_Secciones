"""Portal FastAPI de Perfil Vial — backend de 3 capas para navegador.

Ejecutar desde la RAÍZ del repositorio:
python -m uvicorn web_app.api:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import base64
import csv
import re
from urllib.parse import quote
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
import os
import threading
from zipfile import ZipFile

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from web_app import db_web
from web_app.modelos import DatosVia, DatosRed, RedPorPozos, EditarCalculo, SeleccionLaminas
from web_app.servicios import calcular_via_web, calcular_red_web, renderizar_seccion_aislada, exportar_laminas_seleccionadas, EJEMPLO_CSV, LIMITE_CSV

ESTATICOS = Path(__file__).resolve().parent / 'static'
GRAFICAS = {'via': 'perfil_tres_cotas.png', 'red': 'red_perfil_longitudinal.png'}
BLOQUEO_GRAFICAS = threading.Lock()  # Matplotlib pyplot no es seguro entre hilos.

@asynccontextmanager
async def lifespan(_app: FastAPI):
    db_web.inicializar()
    yield


app = FastAPI(
    title='Perfil Vial | API de ingeniería civil',
    description='API REST académica que reutiliza los cálculos del proyecto de escritorio.',
    version='13.0-web',
    lifespan=lifespan,
)
app.mount('/static', StaticFiles(directory=str(ESTATICOS)), name='static')


def autorizar(x_access_key: str | None = Header(default=None)):
    clave = os.getenv('WEB_ACCESS_KEY', '')
    if clave:
        import hmac
        if not x_access_key or not hmac.compare_digest(x_access_key, clave):
            raise HTTPException(status_code=401, detail='Clave de acceso requerida o incorrecta.')


def _lista_archivos(paquete: bytes):
    with ZipFile(BytesIO(paquete)) as z:
        return [n for n in z.namelist() if '/' not in n and '\\' not in n]


def _respuesta(registro):
    with ZipFile(BytesIO(registro['archivos_zip'])) as z:
        foto = GRAFICAS[registro['tipo']]
        imagen = base64.b64encode(z.read(foto)).decode('ascii')
        archivos = sorted(z.namelist())
    return {
        'id': registro['id'], 'tipo': registro['tipo'], 'nombre': registro['nombre'],
        'fecha': registro['fecha'], 'resumen': registro['resumen'],
        'datos': registro['parametros'], 'imagen_b64': imagen, 'archivos': archivos,
    }


def _error_calculo(exc):
    if isinstance(exc, (ValueError, FileNotFoundError)):
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    raise exc


@app.get('/', include_in_schema=False)
def inicio():
    return FileResponse(ESTATICOS / 'index.html', headers={'Cache-Control': 'no-cache'})


@app.get('/api/estado')
def estado():
    return {'estado': 'activo', 'nombre': 'Perfil Vial', 'version': '13.0-web',
            'modo': 'demostración académica', 'clave_requerida': bool(os.getenv('WEB_ACCESS_KEY', ''))}


@app.get('/api/ejemplo/csv', dependencies=[Depends(autorizar)])
def csv_demostracion():
    return FileResponse(EJEMPLO_CSV, filename='secciones_ejemplo.csv', media_type='text/csv')


@app.get('/api/calculos', dependencies=[Depends(autorizar)])
def listar_calculos(nombre: str = Query(default='', max_length=100),
                   tipo: str = Query(default='', pattern='^(|via|red)$')):
    return db_web.listar(nombre, tipo)


@app.post('/api/calculos/via', status_code=201, dependencies=[Depends(autorizar)])
async def crear_via(archivo: UploadFile = File(...), datos_json: str = Form(...)):
    try:
        datos = DatosVia.model_validate_json(datos_json)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors(include_context=False)) from e
    if not archivo.filename or not archivo.filename.lower().endswith('.csv'):
        raise HTTPException(status_code=422, detail='Solo se acepta un archivo .csv.')
    contenido = await archivo.read(LIMITE_CSV + 1)
    if len(contenido) > LIMITE_CSV:
        raise HTTPException(status_code=413, detail='CSV mayor de 2 MB.')
    try:
        with BLOQUEO_GRAFICAS:
            resumen, paquete = calcular_via_web(datos, contenido)
    except Exception as e:
        _error_calculo(e)
    nuevo = db_web.crear('via', datos.nombre, contenido, datos.model_dump(), resumen, paquete)
    return _respuesta(db_web.obtener(nuevo))


@app.post('/api/calculos/via/ejemplo', status_code=201, dependencies=[Depends(autorizar)])
def crear_via_ejemplo(datos: DatosVia):
    contenido = EJEMPLO_CSV.read_bytes()
    try:
        with BLOQUEO_GRAFICAS:
            resumen, paquete = calcular_via_web(datos, contenido)
    except Exception as e:
        _error_calculo(e)
    nuevo = db_web.crear('via', datos.nombre, contenido, datos.model_dump(), resumen, paquete)
    return _respuesta(db_web.obtener(nuevo))


@app.post('/api/calculos/red', status_code=201, dependencies=[Depends(autorizar)])
def crear_red(datos: DatosRed | RedPorPozos):
    try:
        if isinstance(datos, RedPorPozos):
            datos = datos.a_tramos()
        with BLOQUEO_GRAFICAS:
            resumen, paquete = calcular_red_web(datos)
    except Exception as e:
        _error_calculo(e)
    nuevo = db_web.crear('red', datos.nombre, None, datos.model_dump(), resumen, paquete)
    return _respuesta(db_web.obtener(nuevo))


@app.get('/api/calculos/{id_calculo}', dependencies=[Depends(autorizar)])
def obtener_calculo(id_calculo: int):
    registro = db_web.obtener(id_calculo)
    if registro is None:
        raise HTTPException(status_code=404, detail='Cálculo no encontrado.')
    return _respuesta(registro)


@app.put('/api/calculos/{id_calculo}', dependencies=[Depends(autorizar)])
def editar_calculo(id_calculo: int, edicion: EditarCalculo):
    anterior = db_web.obtener(id_calculo)
    if anterior is None:
        raise HTTPException(status_code=404, detail='Cálculo no encontrado.')
    try:
        campos = {**anterior['parametros'], **edicion.datos, 'nombre': edicion.nombre}
        if anterior['tipo'] == 'via':
            datos = DatosVia.model_validate(campos)
            with BLOQUEO_GRAFICAS:
                resumen, paquete = calcular_via_web(datos, anterior['entrada_csv'])
        else:
            if "pozos" in edicion.datos or "conexiones" in edicion.datos:
                campos.pop("tramos", None)
                datos = RedPorPozos.model_validate(campos).a_tramos()
            else:
                datos = DatosRed.model_validate(campos)
            with BLOQUEO_GRAFICAS:
                resumen, paquete = calcular_red_web(datos)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors(include_context=False)) from e
    except Exception as e:
        _error_calculo(e)
    db_web.actualizar(id_calculo, edicion.nombre, datos.model_dump(), resumen, paquete)
    return _respuesta(db_web.obtener(id_calculo))


@app.delete('/api/calculos/{id_calculo}', dependencies=[Depends(autorizar)])
def eliminar_calculo(id_calculo: int):
    if not db_web.eliminar(id_calculo):
        raise HTTPException(status_code=404, detail='Cálculo no encontrado.')
    return {'ok': True, 'id': id_calculo}


@app.get('/api/calculos/{id_calculo}/archivos/{nombre}', dependencies=[Depends(autorizar)])
def archivo_calculo(id_calculo: int, nombre: str):
    registro = db_web.obtener(id_calculo)
    if registro is None:
        raise HTTPException(status_code=404, detail='Cálculo no encontrado.')
    if nombre == 'paquete.zip':
        contenido = registro['archivos_zip']
        media = 'application/zip'
    else:
        if nombre in {'', '.', '..'} or '/' in nombre or '\\' in nombre:
            raise HTTPException(status_code=404, detail='Archivo no permitido.')
        with ZipFile(BytesIO(registro['archivos_zip'])) as z:
            if nombre not in z.namelist():
                raise HTTPException(status_code=404, detail='Archivo no encontrado.')
            contenido = z.read(nombre)
        media = ('image/png' if nombre.endswith('.png')
                 else 'text/csv; charset=utf-8' if nombre.endswith('.csv')
                 else 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
                 if nombre.endswith('.docx') else 'application/pdf'
                 if nombre.endswith('.pdf') else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                 if nombre.endswith('.xlsx') else 'text/plain; charset=utf-8')
    return Response(content=contenido, media_type=media,
                    headers={'Content-Disposition': f'attachment; filename="{nombre}"'})


@app.get('/api/calculos/{id_calculo}/imagenes', dependencies=[Depends(autorizar)])
def imagenes_calculo(id_calculo: int):
    """Todas las láminas reales, ordenadas para selección por estación/tramo."""
    registro = db_web.obtener(id_calculo)
    if registro is None:
        raise HTTPException(status_code=404, detail='Cálculo no encontrado.')
    with ZipFile(BytesIO(registro['archivos_zip'])) as z:
        return [n for n in sorted(z.namelist()) if n.endswith('.png') and '/' not in n]


@app.get('/api/calculos/{id_calculo}/imagenes/{nombre}', dependencies=[Depends(autorizar)])
def ver_imagen_calculo(id_calculo: int, nombre: str):
    registro = db_web.obtener(id_calculo)
    if registro is None:
        raise HTTPException(status_code=404, detail='Cálculo no encontrado.')
    if not re.fullmatch(r'[\w. -]+\.png', nombre, flags=re.UNICODE):
        raise HTTPException(status_code=404, detail='Nombre no permitido.')
    with ZipFile(BytesIO(registro['archivos_zip'])) as z:
        if nombre not in z.namelist():
            raise HTTPException(status_code=404, detail='Imagen no encontrada.')
        contenido = z.read(nombre)
    return Response(content=contenido, media_type='image/png',
                    headers={'Cache-Control': 'private, max-age=600'})


@app.get('/api/calculos/{id_calculo}/tablas/{nombre}', dependencies=[Depends(autorizar)])
def tabla_calculo(id_calculo: int, nombre: str, pagina: int = Query(1, ge=1),
                 por_pagina: int = Query(50, ge=1, le=200),
                 buscar: str = Query('', max_length=100),
                 vista: str = Query("completa", pattern="^(completa|inicio|final|cotas)$")):
    """Carteras completas con vista paginada y búsqueda, sin alterar valores CSV."""
    registro = db_web.obtener(id_calculo)
    if registro is None:
        raise HTTPException(status_code=404, detail='Cálculo no encontrado.')
    if not re.fullmatch(r'[\w. -]+\.csv', nombre, flags=re.UNICODE):
        raise HTTPException(status_code=404, detail='Nombre no permitido.')
    with ZipFile(BytesIO(registro['archivos_zip'])) as z:
        if nombre not in z.namelist():
            raise HTTPException(status_code=404, detail='Cartera no encontrada.')
        contenido = z.read(nombre)
    filas = csv.reader(BytesIO(contenido).read().decode('utf-8-sig').splitlines())
    cabeceras = next(filas, [])
    todas = list(filas)
    if vista != 'completa':
        from app.vista_cartera import vistas_de_cotas
        archivo = 'cartera_vial_antes_despues.csv' if nombre == 'cartera_vial.csv' else nombre
        opciones = vistas_de_cotas(archivo, cabeceras, todas)
        indice = 1 if vista == 'final' else 0
        if not opciones or indice >= len(opciones) or (vista == 'cotas' and nombre == 'red_cartera_instalacion.csv'):
            raise HTTPException(status_code=422, detail='Vista de cotas no disponible para esta cartera.')
        cabeceras, todas = opciones[indice].encabezados, opciones[indice].filas
    if buscar:
        criterio = buscar.casefold()
        todas = [f for f in todas if any(criterio in c.casefold() for c in f)]
    total = len(todas)
    desde = (pagina - 1) * por_pagina
    return {'archivo': nombre, 'cabeceras': cabeceras,
            'filas': todas[desde:desde + por_pagina], 'total': total,
            'pagina': pagina, 'por_pagina': por_pagina,
            'total_paginas': max(1, (total + por_pagina - 1)//por_pagina)}


@app.get('/api/calculos/{id_calculo}/secciones/{indice}.png', dependencies=[Depends(autorizar)])
def imagen_seccion_por_abscisa(id_calculo: int, indice: int):
    registro=db_web.obtener(id_calculo)
    if registro is None:
        raise HTTPException(status_code=404,detail='Cálculo no encontrado.')
    if registro['tipo']!='via':
        raise HTTPException(status_code=422,detail='Las secciones transversales son del módulo vial.')
    total=int(registro['resumen']['secciones'])
    if not 0 <= indice < total:
        raise HTTPException(status_code=404,detail='Abscisa fuera del levantamiento.')
    datos=DatosVia.model_validate(registro['parametros'])
    with BLOQUEO_GRAFICAS:
        contenido=renderizar_seccion_aislada(datos, registro['entrada_csv'], indice)
    return Response(content=contenido,media_type='image/png',
                    headers={'Cache-Control':'private, max-age=600'})


@app.post('/api/calculos/{id_calculo}/exportar-laminas', dependencies=[Depends(autorizar)])
def descargar_seleccion(id_calculo: int, seleccion: SeleccionLaminas):
    registro = db_web.obtener(id_calculo)
    if registro is None:
        raise HTTPException(status_code=404, detail='Cálculo no encontrado.')
    try:
        with BLOQUEO_GRAFICAS:
            contenido = exportar_laminas_seleccionadas(registro,seleccion)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return Response(contenido,media_type='application/pdf' if seleccion.formato=='pdf' else 'application/zip',
                    headers={'Content-Disposition':f'attachment; filename="laminas_seleccionadas.{seleccion.formato}"'})


@app.get('/api/calculos/{id_calculo}/exportar-tabla/{nombre}', dependencies=[Depends(autorizar)])
def exportar_tabla(id_calculo:int,nombre:str,formato:str=Query('xlsx',pattern='^(xlsx|docx)$')):
    """Una cartera individual, sin recortar filas ni columnas."""
    from tempfile import TemporaryDirectory
    from web_app.exportaciones import generar_excel, generar_word_tabla
    registro=db_web.obtener(id_calculo)
    if registro is None:
        raise HTTPException(status_code=404,detail='Cálculo no encontrado.')
    if not re.fullmatch(r'[\w. -]+\.csv',nombre):
        raise HTTPException(status_code=404,detail='Nombre no permitido.')
    with ZipFile(BytesIO(registro['archivos_zip'])) as z:
        if nombre not in z.namelist():
            raise HTTPException(status_code=404,detail='Cartera no encontrada.')
        datos=z.read(nombre)
    with TemporaryDirectory(prefix='perfil_web_tabla_') as tmp:
        ruta=Path(tmp)/nombre;ruta.write_bytes(datos)
        contenido=generar_excel(Path(tmp)).read_bytes() if formato=='xlsx' else generar_word_tabla(ruta)
    media='application/vnd.openxmlformats-officedocument.'+('spreadsheetml.sheet' if formato=='xlsx' else 'wordprocessingml.document')
    return Response(contenido,media_type=media,headers={'Content-Disposition':f'attachment; filename="{Path(nombre).stem}.{formato}"'})
