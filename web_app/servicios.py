"""Adaptadores WEB hacia los cálculos REALES de Perfil Vial.

No se reescriben fórmulas ni se inventan cotas. Los datos y artefactos se generan
por los módulos originales en una carpeta temporal diferente por petición.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import math

import matplotlib
matplotlib.use('Agg')

from app.alcantarillado import (
    Pozo, Tramo, Interferencia, ParametrosZanja,
)
from app.flujo_red import generar_resultados_red
from app.memoria_obra import crear_memoria_obra
from app.sumideros import Sumidero, evaluar_sumideros, guardar_sumideros_csv, guardar_sumideros_png
from app.rasante import calcular_rasante, guardar_rasante_csv, guardar_rasante_png
from app.transversal import (
    guardar_perfiles_originales_con_diseno, guardar_balance_png,
    ParametrosVia, calcular_via_bv, guardar_via_png, guardar_via_csv,
    guardar_cantidades_csv, guardar_cartera_vial_bv,
    guardar_perfil_tres_cotas_png, guardar_via_resumen,
    guardar_control_drenaje,
)
from web_app.modelos import DatosVia, DatosRed
from app.modelo import muestrear_eje, guardar_muestreo_csv, guardar_muestreo_png
from perfil_vial.parsing import read_survey
from web_app.exportaciones import generar_excel, generar_pdf

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLO_CSV = RAIZ / 'examples' / 'secciones_ejemplo.csv'
LIMITE_CSV = 2 * 1024 * 1024


def empaquetar(carpeta: Path) -> bytes:
    """ZIP con resultados explícitos, sin rutas locales o temporales."""
    buffer = BytesIO()
    archivos = sorted(p for p in carpeta.iterdir() if p.is_file())
    if not archivos:
        raise RuntimeError('El cálculo terminó sin generar archivos.')
    with ZipFile(buffer, 'w', ZIP_DEFLATED) as z:
        for p in archivos:
            z.write(p, arcname=p.name)
    return buffer.getvalue()


def paso_de_campo(csv, paso=None):
    if paso is not None:
        return paso
    sec = read_survey(csv).sections
    distancias = [b.station-a.station for a,b in zip(sec,sec[1:])]
    if not distancias or min(distancias) <= 0:
        raise ValueError('El CSV necesita abscisas distintas y crecientes.')
    return min(distancias)


def calcular_via_web(datos: DatosVia, csv_entrada: bytes) -> tuple[dict, bytes]:
    if not csv_entrada or len(csv_entrada) > LIMITE_CSV:
        raise ValueError('El CSV debe tener entre 1 byte y 2 MB.')
    with TemporaryDirectory(prefix='perfil_web_via_') as temporal:
        carpeta = Path(temporal)
        csv = carpeta / 'levantamiento.csv'
        csv.write_bytes(csv_entrada)
        paso = paso_de_campo(csv, datos.paso_m)
        # Mismas salidas de campo que el botón GENERAR del escritorio.
        from perfil_vial.cli import run as ejecutar_perfiles
        if ejecutar_perfiles([str(csv), '-o', str(carpeta), '--formats', 'png']) != 0:
            raise ValueError('No se pudieron generar los perfiles originales del CSV.')
        rasante = calcular_rasante(csv, paso_m=paso, metodo='constante')
        muestreo = muestrear_eje(csv, paso)
        guardar_muestreo_csv(muestreo, carpeta / 'cotas_eje_interpoladas.csv')
        guardar_muestreo_png(muestreo, carpeta / 'cotas_eje_interpoladas.png')
        p = ParametrosVia(
            ancho_izq_m=datos.ancho_izq_m,
            ancho_der_m=datos.ancho_der_m,
            bombeo_pct=datos.bombeo_pct,
            tipo_pendiente=datos.tipo_pendiente,
            asfalto_m=datos.asfalto_m, base_m=datos.base_m,
            subbase_m=datos.subbase_m, rajon_m=datos.rajon_m,
            incremento_suministro_pct=datos.incremento_suministro_pct,
        )
        sumideros = [Sumidero(**s.model_dump()) for s in datos.sumideros]
        via = calcular_via_bv(
            csv, rasante, p, sumideros=sumideros,
            pendiente_minima_pct=datos.pendiente_minima_pct,
        )
        guardar_rasante_csv(rasante, carpeta / 'rasante_eje.csv')
        guardar_rasante_png(rasante, carpeta / 'rasante_eje.png')
        guardar_via_csv(via, carpeta / 'volumenes_por_seccion.csv')
        guardar_cartera_vial_bv(via, csv, carpeta / 'volumenes_movimiento_tierras.csv')
        guardar_cantidades_csv(via, carpeta / 'cantidades_via.csv')
        guardar_cartera_vial_bv(via, csv, carpeta / 'cartera_vial.csv')
        guardar_cartera_vial_bv(via, csv, carpeta / 'cartera_vial_antes_despues.csv')
        guardar_cartera_vial_bv(via, csv, carpeta / 'cartera_ideal_tres_cotas.csv')
        guardar_via_png(via, carpeta / 'transversal_proyecto.png')
        # Láminas de referencia; el resto se genera por estación bajo demanda.
        for i in sorted({0, len(via.secciones)//2, len(via.secciones)-1}):
            guardar_via_png(via, carpeta / f'seccion_{i+1:03d}.png', indice=i)
        guardar_perfiles_originales_con_diseno(via, csv, carpeta)
        guardar_balance_png(via, carpeta / 'balance_corte_relleno.png')
        guardar_perfil_tres_cotas_png(via, carpeta / 'perfil_tres_cotas.png')
        guardar_via_resumen(via, carpeta / 'resumen_via.txt')
        evaluados = evaluar_sumideros(via, sumideros)
        guardar_control_drenaje(via, evaluados, carpeta / 'control_drenaje.csv')
        if evaluados:
            guardar_sumideros_csv(evaluados, carpeta / 'sumideros_proyecto.csv')
            guardar_sumideros_png(evaluados, carpeta / 'sumideros_ubicacion.png')
        memoria = crear_memoria_obra(carpeta, datos.nombre, tipo='via')
        (carpeta / 'memoria_obra.docx').write_bytes(memoria)
        generar_excel(carpeta)
        generar_pdf(carpeta)
        avisos = list(getattr(via.lineas_drenaje, 'advertencias', []))
        resumen = {
            'longitud_m': float(via.resumen['longitud_m']),
            'excavacion_m3': float(via.resumen['excavacion_m3']),
            'relleno_geometrico_m3': float(via.resumen['relleno_geometrico_m3']),
            'asfalto_compactado_m3': float(via.resumen['asfalto_compactado_m3']),
            'base_compactada_m3': float(via.resumen['base_compactada_m3']),
            'secciones': len(via.secciones),
            'intervalo_m': paso,
            'laminas_seccion': len(via.secciones),
            'secciones_estaciones': [{'indice': i, 'abscisa': sec['abscisa']} for i, sec in enumerate(via.secciones)],
            'ancho_izq_m': datos.ancho_izq_m,
            'ancho_der_m': datos.ancho_der_m,
            'tipo_pendiente': datos.tipo_pendiente,
            'sumideros': len(sumideros),
            'pendiente_media_eje_pct': round(float(rasante.pendiente_media_pct), 4),
            'advertencias': avisos[:60],
            'nota': ('Prediseño geométrico entre cotas medidas. Sin curvas verticales, '
                     'comprobación hidráulica ni revisión normativa. Los semianchos los introduce el usuario.'),
        }
        return resumen, empaquetar(carpeta)


def _pozo(datos, conexion):
    return Pozo(
        nombre=datos.nombre.strip(),
        abscisa_m=datos.abscisa_m,
        cota_rasante_m=datos.cota_rasante_m,
        cota_lomo_exterior_m=datos.cota_lomo_exterior_m,
        cota_batea_exterior_m=datos.cota_batea_exterior_m,
        conexion=conexion,
    )


def calcular_red_web(datos: DatosRed) -> tuple[dict, bytes]:
    tramos = [Tramo(_pozo(t.inicio, 'salida'), _pozo(t.fin, 'entrada'),
                    t.material, t.red) for t in datos.tramos]
    parametros = ParametrosZanja(**datos.parametros.model_dump())
    cruces = [Interferencia(**c.model_dump()) for c in datos.interferencias]
    # No modificar el origen ni aceptar cotas inferidas como mediciones.
    with TemporaryDirectory(prefix='perfil_web_red_') as temporal:
        carpeta = Path(temporal)
        resultado = generar_resultados_red(tramos, parametros, cruces, carpeta)
        memoria = crear_memoria_obra(carpeta, datos.nombre, tipo='red')
        (carpeta / 'memoria_obra.docx').write_bytes(memoria)
        generar_excel(carpeta)
        generar_pdf(carpeta)
        resumen = {
            'longitud_m': float(resultado.cantidades['longitud_m']),
            'tramos': len(tramos),
            'pozos': len({p.nombre.strip().upper() for t in tramos for p in (t.inicio, t.fin)}),
            'excavacion_m3': float(resultado.cantidades.get('excavacion_m3', 0)),
            'numero_tubos': sum(t['tubos_completos_o_cortados'] for t in resultado.tramos),
            'numero_cruces': len(resultado.interferencias),
            'diametros_exteriores_pulg': [round(t['diametro_exterior_pulg'],3) for t in resultado.tramos],
            'longitud_tubo_m': datos.parametros.longitud_efectiva_tubo_m,
            'advertencias': list(resultado.advertencias)[:60],
            'nota': ('Cálculo geométrico preliminar. Lomo, batea y diámetro EXTERIORES. '
                     'Las cotas de instalación en obra permanecen en blanco.'),
        }
        return resumen, empaquetar(carpeta)


def renderizar_seccion_aislada(datos: DatosVia, csv_entrada: bytes, indice: int) -> bytes:
    """Lámina por estación. Recalcula exactamente el mismo modelo, no interpola otros datos."""
    if not csv_entrada:
        raise ValueError('No se conservó el CSV del cálculo.')
    with TemporaryDirectory(prefix='perfil_web_seccion_') as temporal:
        carpeta=Path(temporal)
        csv=carpeta/'mediciones.csv'
        csv.write_bytes(csv_entrada)
        rasante=calcular_rasante(csv, paso_m=paso_de_campo(csv, datos.paso_m), metodo='constante')
        p=ParametrosVia(ancho_izq_m=datos.ancho_izq_m, ancho_der_m=datos.ancho_der_m,
                         bombeo_pct=datos.bombeo_pct, tipo_pendiente=datos.tipo_pendiente,
                         asfalto_m=datos.asfalto_m, base_m=datos.base_m,
                         subbase_m=datos.subbase_m, rajon_m=datos.rajon_m,
                         incremento_suministro_pct=datos.incremento_suministro_pct)
        sumideros=[Sumidero(**x.model_dump()) for x in datos.sumideros]
        via=calcular_via_bv(csv, rasante, p, sumideros=sumideros,
                             pendiente_minima_pct=datos.pendiente_minima_pct)
        if indice < 0 or indice >= len(via.secciones):
            raise IndexError('La abscisa seleccionada no existe en este cálculo.')
        destino=carpeta/'seccion_individual.png'
        guardar_via_png(via, destino, indice=indice)
        return destino.read_bytes()


def exportar_laminas_seleccionadas(registro, seleccion):
    """Exporta las láminas elegidas; las secciones bajo demanda se dibujan una vez."""
    if not seleccion.archivos and not seleccion.estaciones:
        raise ValueError('Selecciona al menos una lámina o sección.')
    with TemporaryDirectory(prefix='perfil_web_laminas_') as temporal:
        carpeta = Path(temporal)
        with ZipFile(BytesIO(registro['archivos_zip'])) as z:
            for n in dict.fromkeys(seleccion.archivos):
                if not n.endswith('.png') or '/' in n or '\\' in n or n not in z.namelist():
                    raise ValueError('Lámina no disponible: ' + n)
                (carpeta / n).write_bytes(z.read(n))
        if seleccion.estaciones:
            if registro['tipo'] != 'via':
                raise ValueError('Las secciones por abscisa corresponden al módulo vial.')
            datos = DatosVia.model_validate(registro['parametros'])
            origen = carpeta / 'origen.csv'
            origen.write_bytes(registro['entrada_csv'])
            r = calcular_rasante(origen, paso_m=paso_de_campo(origen, datos.paso_m), metodo='constante')
            p = ParametrosVia(ancho_izq_m=datos.ancho_izq_m, ancho_der_m=datos.ancho_der_m,
                bombeo_pct=datos.bombeo_pct, tipo_pendiente=datos.tipo_pendiente,
                asfalto_m=datos.asfalto_m, base_m=datos.base_m, subbase_m=datos.subbase_m,
                rajon_m=datos.rajon_m, incremento_suministro_pct=datos.incremento_suministro_pct)
            via = calcular_via_bv(origen,r,p,sumideros=[Sumidero(**s.model_dump()) for s in datos.sumideros],
                                pendiente_minima_pct=datos.pendiente_minima_pct)
            for i in sorted(set(seleccion.estaciones)):
                if not 0 <= i < len(via.secciones):
                    raise ValueError('Abscisa fuera del levantamiento.')
                guardar_via_png(via,carpeta/f'seccion_{i+1:03d}.png',indice=i)
            origen.unlink()
        if seleccion.formato=='pdf':
            return generar_pdf(carpeta).read_bytes()
        return empaquetar(carpeta)
