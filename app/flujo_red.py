"""Producción comprobable de archivos de redes, independiente de la GUI.

Los resultados nuevos se generan en una carpeta temporal y se publican
solo si todas las exportaciones terminan. Un error no borra una lámina
anterior válida, ni deja un PNG incompleto como si hubiera sido exitoso.
"""
from __future__ import annotations

import csv
from pathlib import Path
from tempfile import TemporaryDirectory

from app.alcantarillado import (
    Interferencia, ParametrosZanja, Tramo, ResultadoRed,
    calcular_red, guardar_red_tramos, guardar_red_cartera,
    guardar_red_cantidades, guardar_interferencias,
    guardar_red_resumen, guardar_red_perfil_general, guardar_red_png,
)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def es_png_valido(ruta: str | Path) -> bool:
    """Inspección básica del archivo generado, sin modificar la imagen."""
    ruta = Path(ruta)
    try:
        with ruta.open('rb') as f:
            return f.read(8) == PNG_SIGNATURE and ruta.stat().st_size > 1024
    except (OSError, ValueError):
        return False


def generar_resultados_red(
    tramos: list[Tramo], parametros: ParametrosZanja,
    cruces: list[Interferencia], carpeta: str | Path,
) -> ResultadoRed:
    """Calcula, guarda y valida las láminas y carteras de una red.

    Usa directorio temporal para no sustituir los últimos resultados si
    falla el cálculo, una exportación o la generación de las imágenes.
    """
    resultado = calcular_red(tramos, parametros, cruces)
    destino = Path(carpeta)
    destino.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix=".red_nueva_", dir=destino) as temporal:
        tmp = Path(temporal)
        guardar_red_tramos(resultado, tmp / 'red_tramos.csv')
        guardar_red_cartera(resultado, tmp / 'red_cartera_instalacion.csv')
        guardar_red_cantidades(resultado, tmp / 'red_cantidades.csv')
        guardar_interferencias(resultado, tmp / 'red_interferencias.csv')
        guardar_red_resumen(resultado, tmp / 'red_resumen.txt')
        guardar_red_perfil_general(resultado, tmp / 'red_perfil_longitudinal.png')
        for k in range(len(resultado.tramos)):
            guardar_red_png(resultado, tmp / f'red_perfil_tramo_{k+1:03d}.png', k)

        # CSV de origen sin inventar observaciones de campo.
        with (tmp / 'entrada_tramos_red.csv').open('w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(['Pozo_salida', 'Pozo_entrada', 'Abscisa_salida_m', 'Abscisa_entrada_m',
                        'Rasante_salida_m', 'Rasante_entrada_m', 'Lomo_salida_exterior_m',
                        'Batea_salida_exterior_m', 'Lomo_entrada_exterior_m',
                        'Batea_entrada_exterior_m', 'Material', 'Tipo_red'])
            for t in tramos:
                a, b = t.inicio, t.fin
                w.writerow([a.nombre, b.nombre, a.abscisa_m, b.abscisa_m,
                            a.cota_rasante_m, b.cota_rasante_m,
                            a.cota_lomo_exterior_m, a.cota_batea_exterior_m,
                            b.cota_lomo_exterior_m, b.cota_batea_exterior_m,
                            t.material, t.red])

        pngs = list(tmp.glob('*.png'))
        esperadas = 1 + len(resultado.tramos)
        if len(pngs) != esperadas or any(not es_png_valido(p) for p in pngs):
            raise RuntimeError('No se pudieron verificar todas las láminas PNG generadas.')
        for csv_requerido in ('red_tramos.csv', 'red_cartera_instalacion.csv',
                              'red_cantidades.csv', 'entrada_tramos_red.csv'):
            p = tmp / csv_requerido
            if not p.is_file() or p.stat().st_size == 0:
                raise RuntimeError(f'Archivo de resultados incompleto: {csv_requerido}')

        # Si hay menos tramos ahora que en el cálculo anterior, no dejar
        # imágenes huérfanas que confundan la vista y el historial.
        anteriores = list(destino.glob('red_perfil_tramo_*.png'))
        for archivo in tmp.iterdir():
            archivo.replace(destino / archivo.name)
        nombres_actuales = {p.name for p in pngs}
        for anterior in anteriores:
            if anterior.name not in nombres_actuales and anterior.exists():
                anterior.unlink()

    return resultado
