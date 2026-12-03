"""Integración de V12: no sustituye las cotas de campo ni permite datos simulados sin aviso."""
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from web_app import servicios
from web_app.api import app


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv('PERFIL_WEB_DB', str(tmp_path/'web_prueba_v12.db'))
    monkeypatch.delenv('WEB_ACCESS_KEY', raising=False)
    monkeypatch.setattr(servicios, 'crear_memoria_obra', lambda *a, **kw: b'DOCX-FICTICIO-SOLO-TEST')
    with TestClient(app) as c:
        yield c


def test_version_12_y_componentes_frontend(cliente):
    assert cliente.get('/api/estado').json()['version'] == '13.0-web'
    r = cliente.get('/')
    assert r.status_code == 200
    assert 'id="sumideros"' in r.text
    assert 'id="interferencias"' in r.text
    assert 'id="visor-grande"' in r.text
    script = cliente.get('/static/app.js')
    assert script.status_code == 200 and 'construirComplementos' in script.text


def test_via_todas_las_abscisas_y_exportaciones(cliente):
    datos = {'nombre':'Verificación geométrica - ejemplo SINTÉTICO',
             'ancho_izq_m':2,'ancho_der_m':2,'paso_m':3}
    r = cliente.post('/api/calculos/via/ejemplo', json=datos)
    assert r.status_code == 201,r.text
    d=r.json(); id_=d['id']
    assert d['resumen']['secciones']==21
    assert len(d['resumen']['secciones_estaciones'])==21
    assert 'perfil_longitudinal_izquierdo_comparativo.png' in d['archivos']
    assert 'perfil_longitudinal_derecho_comparativo.png' in d['archivos']
    assert 'balance_corte_relleno.png' in d['archivos']
    assert 'puntos_bajos.csv' in d['archivos']
    assert 'cotas_eje_interpoladas.csv' in d['archivos']
    assert 'cartera_vial_antes_despues.csv' in d['archivos']
    vista=cliente.get(f'/api/calculos/{id_}/tablas/cartera_vial.csv?vista=cotas')
    assert vista.status_code==200,vista.text
    assert 'BV IZQ EXISTENTE (m)' in vista.json()['cabeceras']
    seleccion=cliente.post(f'/api/calculos/{id_}/exportar-laminas',json={'estaciones':[2,15],'formato':'zip'})
    assert seleccion.status_code==200,seleccion.text
    with ZipFile(BytesIO(seleccion.content)) as z:
        assert set(z.namelist())=={'seccion_003.png','seccion_016.png'}
    assert cliente.post(f'/api/calculos/{id_}/exportar-laminas',json={'estaciones':[21],'formato':'pdf'}).status_code==422
    assert 'carteras_y_cantidades.xlsx' in d['archivos']
    assert 'laminas_perfiles_y_secciones.pdf' in d['archivos']
    for idx in (0,10,20):
        seccion=cliente.get(f'/api/calculos/{id_}/secciones/{idx}.png')
        assert seccion.status_code == 200
        assert seccion.content.startswith(b'\x89PNG\r\n\x1a\n')
    assert cliente.get(f'/api/calculos/{id_}/secciones/21.png').status_code == 404
    imagenes=cliente.get(f'/api/calculos/{id_}/imagenes').json()
    assert 'perfil_tres_cotas.png' in imagenes
    otro=cliente.get(f'/api/calculos/{id_}/imagenes/{imagenes[0]}')
    assert otro.status_code==200 and otro.headers['content-type']=='image/png'
    tabla=cliente.get(f'/api/calculos/{id_}/tablas/cartera_vial.csv?pagina=2&por_pagina=10').json()
    assert tabla['pagina']==2 and tabla['total']>=21 and len(tabla['filas'])==10
    assert len(tabla['cabeceras'])>6
    filtro=cliente.get(f'/api/calculos/{id_}/tablas/cartera_vial.csv?buscar=K0%2B020').json()
    assert filtro['total']>=1
    pdf=cliente.get(f'/api/calculos/{id_}/archivos/laminas_perfiles_y_secciones.pdf')
    assert pdf.status_code==200 and pdf.content.startswith(b'%PDF')
    excel=cliente.get(f'/api/calculos/{id_}/archivos/carteras_y_cantidades.xlsx')
    assert excel.status_code==200
    libro=load_workbook(BytesIO(excel.content),read_only=True,data_only=True)
    assert len(libro.sheetnames)>=4
    libro.close()


def test_red_cartera_incluye_cotas_inicio_final(cliente):
    red={'nombre':'Red SINTÉTICA tres pozos','tramos':[
      {'inicio':{'nombre':'P1','abscisa_m':0,'cota_rasante_m':100,'cota_lomo_exterior_m':98.5,'cota_batea_exterior_m':98.2},
       'fin':{'nombre':'P2','abscisa_m':30,'cota_rasante_m':99.6,'cota_lomo_exterior_m':98.1,'cota_batea_exterior_m':97.8},'material':'PVC','red':'PLUVIAL'},
      {'inicio':{'nombre':'P2','abscisa_m':30,'cota_rasante_m':99.6,'cota_lomo_exterior_m':98.08,'cota_batea_exterior_m':97.78},
       'fin':{'nombre':'P3','abscisa_m':60,'cota_rasante_m':99.1,'cota_lomo_exterior_m':97.64,'cota_batea_exterior_m':97.34},'material':'CONCRETO','red':'RESIDUAL'}]}
    respuesta=cliente.post('/api/calculos/red',json=red)
    assert respuesta.status_code==201, respuesta.text
    d=respuesta.json(); id_=d['id']
    assert d['resumen']['pozos']==3 and d['resumen']['tramos']==2
    assert len(d['resumen']['diametros_exteriores_pulg'])==2
    assert 'red_perfil_tramo_001.png' in d['archivos']
    assert 'red_perfil_tramo_002.png' in d['archivos']
    tab=cliente.get(f'/api/calculos/{id_}/tablas/red_cartera_instalacion.csv?por_pagina=3').json()
    assert tab['total']>2
    campos=' | '.join(tab['cabeceras'])
    for campo in ['LOMO EXTERIOR','BATEA EXTERIOR','FONDO EXCAVACIÓN']:
        assert campo in campos
    excel=cliente.get(f'/api/calculos/{id_}/archivos/carteras_y_cantidades.xlsx')
    assert excel.status_code==200
    assert cliente.delete(f'/api/calculos/{id_}').status_code==200
    assert cliente.get(f'/api/calculos/{id_}/imagenes').status_code==404


def test_controles_imagenes_y_carteras_con_clave(cliente,monkeypatch):
    monkeypatch.setenv('WEB_ACCESS_KEY','s3cr3t_demo')
    assert cliente.get('/api/calculos/1/imagenes').status_code==401
    assert cliente.get('/api/calculos/1/tablas/cartera_vial.csv').status_code==401
    assert cliente.get('/api/calculos/1/secciones/0.png').status_code==401
    assert cliente.get('/api/calculos',headers={'X-Access-Key':'s3cr3t_demo'}).status_code==200
