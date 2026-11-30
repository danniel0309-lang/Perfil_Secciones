"""V10.9: las cotas deben estar en primer plano, no escondidas por corte en GUI."""
import csv
import pytest
from app.vista_cartera import vistas_de_cotas
from tests.test_v107_cartera_y_etiquetas import escenario
from app.alcantarillado import guardar_red_cartera


def test_resumen_red_incluye_cotas_de_ambos_extremos(tmp_path):
    archivo = guardar_red_cartera(escenario(), tmp_path / 'red_cartera_instalacion.csv')
    with archivo.open(encoding='utf-8-sig', newline='') as f:
        datos = list(csv.reader(f))
    vistas = vistas_de_cotas(archivo.name, datos[0], datos[1:])
    assert len(vistas) == 2
    assert len(vistas[0].filas) == len(vistas[1].filas) == 12
    for vista in vistas:
        assert vista.encabezados[:3] == ['Tramo', 'Tubo N°', 'Abscisa']
        assert vista.encabezados[3:9] == [
            'Rasante (m)', 'Lomo exterior (m)', 'Batea exterior (m)',
            'Triturado sup. (m)', 'Triturado inf. (m)', 'Fondo exc. (m)'
        ]
    inicio, fin = vistas
    assert inicio.filas[0][4] == '100.5000'  # lomo inicial ingresado
    assert fin.filas[5][4] == '100.0500'  # lomo entrada pozo intermedio
    assert inicio.filas[6][4] == '99.8000'  # lomo salida pozo intermedio
    assert float(inicio.filas[0][5]) < float(inicio.filas[0][4])
    assert float(inicio.filas[0][8]) < float(inicio.filas[0][5])


def test_resumen_no_inventa_columnas_ausentes():
    with pytest.raises(ValueError, match='no tiene las columnas'):
        vistas_de_cotas('red_cartera_instalacion.csv', ['TRAMO', 'TUBO No.'], [['A-B', '1']])


def test_cartera_vial_prioriza_siete_cotas():
    enc = ['Abscisa'] + [f'{n} {s} (m)' for s in ('EXISTENTE','PROYECTO')
                          for n in ('BV IZQ','EJE','BV DER')]
    filas=[['K0+000','10','11','12','10.1','11.1','12.1']]
    v=vistas_de_cotas('cartera_vial_antes_despues.csv', enc, filas)
    assert len(v)==1
    assert v[0].filas==filas


def test_archivos_diferentes_no_tienen_vista_especial():
    assert vistas_de_cotas('red_cantidades.csv', ['Concepto'], [['longitud_m']]) == []
