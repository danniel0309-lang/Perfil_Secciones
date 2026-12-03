"""Pruebas HTTP de FastAPI con los motores de cálculo reales.

Solo la memoria docxtpl se sustituye durante estos tests por bytes centinela,
porque el archivo ZIP de prueba no valida la generación real de Word. Esa
integración requiere docxtpl instalado y debe verificarse en Ubuntu.
"""
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from web_app import servicios
from web_app.api import app


def _red_ejemplo():
    return {
        'nombre': 'Tres pozos ilustrativos',
        'tramos': [
            {
                'inicio': {'nombre':'PZ1','abscisa_m':0,'cota_rasante_m':100,
                           'cota_lomo_exterior_m':98.6,'cota_batea_exterior_m':98.3},
                'fin': {'nombre':'PZ2','abscisa_m':30,'cota_rasante_m':99.6,
                        'cota_lomo_exterior_m':98.15,'cota_batea_exterior_m':97.85},
            },
            {
                'inicio': {'nombre':'PZ2','abscisa_m':30,'cota_rasante_m':99.6,
                           'cota_lomo_exterior_m':98.13,'cota_batea_exterior_m':97.83},
                'fin': {'nombre':'PZ3','abscisa_m':60,'cota_rasante_m':99,
                        'cota_lomo_exterior_m':97.68,'cota_batea_exterior_m':97.38},
            }
        ],
    }


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('PERFIL_WEB_DB', str(tmp_path / 'web_prueba.db'))
    monkeypatch.delenv('WEB_ACCESS_KEY', raising=False)
    monkeypatch.setattr(servicios, 'crear_memoria_obra', lambda *a, **kw: b'PRUEBA-DOCX-SIMULADO')
    with TestClient(app) as c:
        yield c


def test_estado_y_frontend(client):
    assert client.get('/api/estado').json()['estado'] == 'activo'
    assert client.get('/').status_code == 200
    assert 'Perfil Vial' in client.get('/').text
    assert client.get('/docs').status_code == 200


def test_datos_red_validacion_y_CRUD_completo(client):
    datos = _red_ejemplo()
    creado = client.post('/api/calculos/red', json=datos)
    assert creado.status_code == 201, creado.text
    registro = creado.json()
    assert registro['resumen']['tramos'] == 2
    assert registro['resumen']['pozos'] == 3
    assert registro['resumen']['longitud_m'] == 60
    assert 'red_cartera_instalacion.csv' in registro['archivos']
    numero = registro['id']

    png = client.get(f'/api/calculos/{numero}/archivos/red_perfil_longitudinal.png')
    assert png.status_code == 200 and png.content.startswith(b'\x89PNG\r\n\x1a\n')
    csv = client.get(f'/api/calculos/{numero}/archivos/red_cartera_instalacion.csv').content.decode('utf-8-sig')
    assert 'COTA BATEA EXTERIOR teórica inicio (m)' in csv
    assert 'COTA LOMO EXTERIOR teórica final (m)' in csv
    assert 'COTA FONDO EXCAVACIÓN teórica inicio (m)' in csv

    listado = client.get('/api/calculos?nombre=tres&tipo=red')
    assert listado.status_code == 200 and len(listado.json()) == 1
    actual = client.put(f'/api/calculos/{numero}', json={'nombre':'Red actualizada', 'datos':{}})
    assert actual.status_code == 200 and actual.json()['nombre'] == 'Red actualizada'
    with ZipFile(BytesIO(client.get(f'/api/calculos/{numero}/archivos/paquete.zip').content)) as z:
        assert 'memoria_obra.docx' in z.namelist()
        assert 'red_cartera_instalacion.csv' in z.namelist()
    assert client.delete(f'/api/calculos/{numero}').status_code == 200
    assert client.get(f'/api/calculos/{numero}').status_code == 404
    assert client.put(f'/api/calculos/{numero}', json={'nombre': 'nada'}).status_code == 404
    assert client.delete(f'/api/calculos/{numero}').status_code == 404


def test_via_reutiliza_calculo_y_recalcula_put(client):
    datos = {'nombre':'Vía de ejemplo (no obra real)', 'ancho_izq_m':2.0,
             'ancho_der_m':2.0,'bombeo_pct':2.0}
    creado = client.post('/api/calculos/via/ejemplo', json=datos)
    assert creado.status_code == 201, creado.text
    r = creado.json(); id_ = r['id']
    assert r['resumen']['secciones'] == 21
    assert r['resumen']['longitud_m'] == 400.0
    assert r['resumen']['excavacion_m3'] > 0
    assert 'perfil_tres_cotas.png' in r['archivos']
    assert 'cartera_vial.csv' in r['archivos']
    assert 'memoria_obra.docx' in r['archivos']

    anterior = r['resumen']['base_compactada_m3']
    editado = client.put(f'/api/calculos/{id_}', json={
        'nombre':'Vía modificada', 'datos':{'ancho_der_m':3.0}
    })
    assert editado.status_code == 200, editado.text
    assert editado.json()['resumen']['base_compactada_m3'] > anterior
    assert client.get(f'/api/calculos/{id_}').json()['datos']['ancho_der_m'] == 3.0


def test_errores_422_y_clave_de_acceso(client, monkeypatch):
    assert client.post('/api/calculos/via/ejemplo', json={'nombre':'invalida', 'ancho_izq_m':-2, 'ancho_der_m':2}).status_code == 422
    assert client.post('/api/calculos/red', json={'nombre':'red vacía', 'tramos': []}).status_code == 422
    monkeypatch.setenv('WEB_ACCESS_KEY', 'clave_de_prueba_segura')
    assert client.get('/api/calculos').status_code == 401
    assert client.get('/api/calculos', headers={'X-Access-Key':'equivocada'}).status_code == 401
    assert client.get('/api/calculos', headers={'X-Access-Key':'clave_de_prueba_segura'}).status_code == 200
    assert client.get('/api/estado').status_code == 200


def test_subida_csv_real_y_sumideros(client):
    import json
    ruta = servicios.EJEMPLO_CSV
    formulario = {
        'nombre':'Prueba con CSV cargado',
        'ancho_izq_m':2.0, 'ancho_der_m':2.0,
        'sumideros':[{
            'nombre':'S1', 'abscisa_m':100.0, 'costado':'IZQ',
            'cota_rejilla_m':2537.8
        }],
    }
    with ruta.open('rb') as f:
        r = client.post('/api/calculos/via',
            data={'datos_json':json.dumps(formulario)},
            files={'archivo':('levantamiento.csv', f,'text/csv')})
    assert r.status_code == 201, r.text
    datos = r.json()
    assert datos['resumen']['sumideros'] == 1
    assert 'sumideros_proyecto.csv' in datos['archivos']
    assert 'sumideros_ubicacion.png' in datos['archivos']
