"""Vistas de carteras que priorizan cotas sin alterar los CSV originales.

El motor numérico y la exportación completa se conservan intactos.
Este módulo solo reorganiza las columnas de lectura en pantalla.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VistaCotas:
    titulo: str
    encabezados: list[str]
    filas: list[list[str]]


def _resumir(titulo: str, encabezados: list[str], filas: list[list[str]],
             columnas: list[tuple[str, str]]) -> VistaCotas:
    """Selecciona columnas por nombre real, nunca por posición aproximada."""
    faltantes = [clave for _, clave in columnas if clave not in encabezados]
    if faltantes:
        raise ValueError('La cartera no tiene las columnas requeridas: ' + ', '.join(faltantes))
    indices = [encabezados.index(clave) for _, clave in columnas]
    return VistaCotas(
        titulo=titulo,
        encabezados=[etiqueta for etiqueta, _ in columnas],
        filas=[[fila[i] if i < len(fila) else '' for i in indices] for fila in filas],
    )


def vistas_de_cotas(nombre_archivo: str, encabezados: list[str], filas: list[list[str]]) -> list[VistaCotas]:
    """Crea tablas legibles con TODAS las cotas por extremos para la GUI.

    Las cotas que no estén en el archivo no se suponen ni se interpolan aquí.
    """
    if nombre_archivo == 'red_cartera_instalacion.csv':
        vistas = []
        for extremo, nombre in [('inicio', 'INICIO'), ('final', 'FINAL')]:
            columnas = [
                ('Tramo', 'TRAMO'),
                ('Tubo N°', 'TUBO No.'),
                ('Abscisa', f'ABSCISA {"INICIO" if extremo == "inicio" else "FINAL"}'),
                ('Rasante (m)', f'COTA TERRENO / RASANTE {extremo} (m)'),
                ('Lomo exterior (m)', f'COTA LOMO EXTERIOR teórica {extremo} (m)'),
                ('Batea exterior (m)', f'COTA BATEA EXTERIOR teórica {extremo} (m)'),
                ('Triturado sup. (m)', f'COTA SUPERIOR TRITURADO teórica {extremo} (m)'),
                ('Triturado inf. (m)', f'COTA INFERIOR TRITURADO teórica {extremo} (m)'),
                ('Fondo exc. (m)', f'COTA FONDO EXCAVACIÓN teórica {extremo} (m)'),
                ('Prof. exc. (m)', f'PROFUNDIDAD EXCAVACIÓN teórica {extremo} (m)'),
            ]
            vistas.append(_resumir(f'COTAS TEÓRICAS — {nombre} DE CADA TUBO', encabezados, filas, columnas))
        return vistas

    if nombre_archivo in ('cartera_vial_antes_despues.csv', 'cartera_ideal_tres_cotas.csv'):
        # La cartera preliminar muestra vacías las cotas BV de proyecto mientras
        # no se cuente con los semianchos; no se fabrican esos valores.
        columnas = [('Abscisa', 'Abscisa')]
        columnas += [(f'{n} EXISTENTE (m)', f'{n} EXISTENTE (m)')
                     for n in ('BV IZQ', 'EJE', 'BV DER')]
        columnas += [(f'{n} PROYECTO (m)', f'{n} PROYECTO (m)')
                     for n in ('BV IZQ', 'EJE', 'BV DER')]
        return [_resumir('COTAS VIALES — CAMPO Y PROYECTO', encabezados, filas, columnas)]

    return []
