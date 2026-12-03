"""V13: misma topología del formulario de V10.9, no dos pozos por tramo."""
from copy import deepcopy
import csv
import io
from zipfile import ZipFile
from fastapi.testclient import TestClient
import pytest
from app.formularios import crear_tramos_desde_pozos
from app.alcantarillado import calcular_red, ParametrosZanja
from web_app.api import app
from web_app.modelos import RedPorPozos, CruceEntrada
from web_app import servicios


def ejemplo():
    return dict(nombre='Ejemplo sintético', pozos=[
        dict(nombre='PZ1', abscisa=0, rasante=100, lomo_salida=98.6),
        dict(nombre='PZ2', abscisa=30, rasante=99.6, lomo_entrada=98.15, lomo_salida=98.13),
        dict(nombre='PZ3', abscisa=60, rasante=99, lomo_entrada=97.68),
    ], conexiones=[dict(material='PVC',red='PLUVIAL',diametro_exterior_pulg=12),
                  dict(material='CONCRETO',red='RESIDUAL',diametro_exterior_pulg=10)],
        interferencias=[dict(tramo=2,abscisa_m=45,servicio='GAS',cota_superior_m=98.7,diametro_exterior_pulg=4)])


def test_convierte_con_mismo_modelo_de_escritorio():
    entrada=ejemplo(); nuevo=RedPorPozos.model_validate(entrada).a_tramos()
    original=crear_tramos_desde_pozos(entrada['pozos'],entrada['conexiones'])
    for n,o in zip(nuevo.tramos,original):
        assert n.inicio.cota_lomo_exterior_m==o.inicio.cota_lomo_exterior_m
        assert n.fin.cota_lomo_exterior_m==o.fin.cota_lomo_exterior_m
        assert n.inicio.cota_batea_exterior_m==o.inicio.cota_batea_exterior_m
        assert n.fin.cota_batea_exterior_m==o.fin.cota_batea_exterior_m
    assert nuevo.tramos[0].fin.nombre==nuevo.tramos[1].inicio.nombre=='PZ2'
    assert nuevo.tramos[0].fin.cota_lomo_exterior_m==98.15
    assert nuevo.tramos[1].inicio.cota_lomo_exterior_m==98.13
    assert nuevo.tramos[0].fin.cota_batea_exterior_m==pytest.approx(98.15-12*.0254)
    assert nuevo.tramos[1].inicio.cota_batea_exterior_m==pytest.approx(98.13-10*.0254)
    assert nuevo.interferencias[0].cota_inferior_m==pytest.approx(98.7-4*.0254)


@pytest.mark.parametrize('cambio', ['sin_salida','sin_entrada','duplicado','no_creciente','menos_tramos','diametro_y_batea'])
def test_no_adivina_cotas_ni_identidad(cambio):
    d=ejemplo()
    if cambio=='sin_salida': del d['pozos'][1]['lomo_salida']
    if cambio=='sin_entrada': del d['pozos'][1]['lomo_entrada']
    if cambio=='duplicado': d['pozos'][2]['nombre']='PZ2'
    if cambio=='no_creciente': d['pozos'][2]['abscisa']=20
    if cambio=='menos_tramos': d['conexiones'].pop()
    if cambio=='diametro_y_batea': d['pozos'][1]['batea_salida']=97.8
    with pytest.raises(ValueError): RedPorPozos.model_validate(d).a_tramos()


def test_cotas_medidas_compatibles_sin_asignar_diametro_comercial():
    d=ejemplo();d['conexiones'][0].pop('diametro_exterior_pulg')
    d['pozos'][0]['batea_salida']=98.3;d['pozos'][1]['batea_entrada']=97.85
    r=RedPorPozos.model_validate(d).a_tramos()
    assert r.tramos[0].inicio.cota_batea_exterior_m==98.3
    assert r.tramos[0].fin.cota_batea_exterior_m==97.85


@pytest.fixture
def cliente(tmp_path,monkeypatch):
    monkeypatch.setenv('PERFIL_WEB_DB',str(tmp_path/'test.db'))
    monkeypatch.delenv('WEB_ACCESS_KEY',raising=False)
    # El motor y todos los otros archivos son reales; docxtpl no está en este entorno.
    monkeypatch.setattr(servicios,'crear_memoria_obra',lambda *a,**k:b'SENTINELA SOLO PRUEBA')
    with TestClient(app) as c: yield c


def test_api_tres_pozos_y_carteras_reales(cliente):
    d=ejemplo();r=cliente.post('/api/calculos/red',json=d)
    assert r.status_code==201,r.text
    r=r.json();id_=r['id']
    assert r['resumen']['pozos']==3 and r['resumen']['tramos']==2
    assert r['resumen']['diametros_exteriores_pulg']==[12,10]
    for lado in ['inicio','final']:
        t=cliente.get(f'/api/calculos/{id_}/tablas/red_cartera_instalacion.csv?vista={lado}').json()
        assert 'Lomo exterior (m)' in t['cabeceras'] and 'Batea exterior (m)' in t['cabeceras']
        assert 'Fondo exc. (m)' in t['cabeceras']
    paquete=cliente.get(f'/api/calculos/{id_}/archivos/paquete.zip').content
    with ZipFile(io.BytesIO(paquete)) as z:
        entradas=list(csv.DictReader(io.StringIO(z.read('entrada_tramos_red.csv').decode('utf-8-sig'))))
        assert len(entradas)==2
        assert entradas[0]['Pozo_entrada']==entradas[1]['Pozo_salida']=='PZ2'
        assert float(entradas[0]['Lomo_entrada_exterior_m'])==98.15
        assert float(entradas[1]['Lomo_salida_exterior_m'])==98.13
        for f in ('red_perfil_longitudinal.png','red_perfil_tramo_001.png','red_perfil_tramo_002.png'):
            assert z.read(f).startswith(b'\x89PNG')
    # Exportación de selección y de cartera individual (motores reales).
    seleccion={'archivos':['red_perfil_tramo_001.png','red_perfil_tramo_002.png'],'formato':'zip'}
    export=cliente.post(f'/api/calculos/{id_}/exportar-laminas',json=seleccion)
    assert export.status_code==200,export.text
    with ZipFile(io.BytesIO(export.content)) as z:
        assert set(z.namelist())==set(seleccion['archivos'])
    export=cliente.post(f'/api/calculos/{id_}/exportar-laminas',json={**seleccion,'formato':'pdf'})
    assert export.status_code==200 and export.content.startswith(b'%PDF')
    for formato in ['xlsx','docx']:
        export=cliente.get(f'/api/calculos/{id_}/exportar-tabla/red_cartera_instalacion.csv?formato={formato}')
        assert export.status_code==200,export.text
        with ZipFile(io.BytesIO(export.content)) as z:
            assert ('xl/workbook.xml' if formato=='xlsx' else 'word/document.xml') in z.namelist()
    assert cliente.post(f'/api/calculos/{id_}/exportar-laminas',json={'archivos':['../dato.png']}).status_code==422
    # PUT debe reemplazar la configuración, no mezclar los tramos antiguos.
    d['pozos'][-1]['lomo_salida']=97.5
    d['pozos'].append(dict(nombre='PZ4',abscisa=90,rasante=98.6,lomo_entrada=97.1))
    d['conexiones'].append(dict(diametro_exterior_pulg=8))
    r=cliente.put(f'/api/calculos/{id_}',json={'nombre':'Cuatro pozos','datos':{k:v for k,v in d.items() if k!='nombre'}})
    assert r.status_code==200,r.text
    assert r.json()['resumen']['pozos']==4 and r.json()['resumen']['tramos']==3
    assert cliente.get(f'/api/calculos/{id_}').json()['datos']['tramos'][2]['inicio']['nombre']=='PZ3'


def test_api_rechaza_tramos_legacy_desconectados(cliente):
    d=RedPorPozos.model_validate(ejemplo()).a_tramos().model_dump()
    d['tramos'][1]['inicio']['abscisa_m']=31
    assert cliente.post('/api/calculos/red',json=d).status_code==422
