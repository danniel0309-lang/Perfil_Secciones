"""V10.8: comprobaciones reales del flujo de generación de alcantarillado."""
from pathlib import Path
import pytest

from app.formularios import crear_tramos_desde_pozos
from app.alcantarillado import ParametrosZanja
from app.flujo_red import generar_resultados_red, es_png_valido


def datos_validos():
    pozos = [
        {'nombre':'P1','abscisa':'0','rasante':'102','lomo_salida':'100.5'},
        {'nombre':'P2','abscisa':'30','rasante':'101.5','lomo_entrada':'100.0'},
    ]
    tramos = [{'material':'PVC','red':'PLUVIAL','diametro_exterior_pulg':'8'}]
    return crear_tramos_desde_pozos(pozos, tramos)


def test_proceso_completo_publica_grafica_y_cartera(tmp_path):
    r=generar_resultados_red(datos_validos(),ParametrosZanja(),[],tmp_path/'redes')
    carpeta=tmp_path/'redes'
    assert len(r.tramos)==1
    assert es_png_valido(carpeta/'red_perfil_longitudinal.png')
    assert es_png_valido(carpeta/'red_perfil_tramo_001.png')
    assert (carpeta/'red_cartera_instalacion.csv').stat().st_size>100
    assert (carpeta/'entrada_tramos_red.csv').stat().st_size>100
    assert not list(carpeta.glob('.red_nueva_*'))


def test_entrada_incorrecta_no_destruye_png_anterior(tmp_path):
    carpeta=tmp_path/'redes'
    generar_resultados_red(datos_validos(),ParametrosZanja(),[],carpeta)
    archivo=carpeta/'red_perfil_longitudinal.png'
    anterior=archivo.read_bytes()
    with pytest.raises(ValueError, match='longitud de tubo positiva'):
        generar_resultados_red(datos_validos(),ParametrosZanja(longitud_efectiva_tubo_m=0),[],carpeta)
    assert archivo.read_bytes()==anterior


def test_fallo_al_dibujar_no_sustituye_ultima_lamina(tmp_path, monkeypatch):
    from app import flujo_red
    carpeta=tmp_path/'redes'
    generar_resultados_red(datos_validos(),ParametrosZanja(),[],carpeta)
    archivo=carpeta/'red_perfil_longitudinal.png'
    anterior=archivo.read_bytes()

    def falla(*args, **kwargs):
        raise RuntimeError('Simulación de error de Matplotlib')

    monkeypatch.setattr(flujo_red, 'guardar_red_perfil_general', falla)
    with pytest.raises(RuntimeError, match='Matplotlib'):
        generar_resultados_red(datos_validos(),ParametrosZanja(),[],carpeta)
    assert archivo.read_bytes()==anterior
    assert not list(carpeta.glob('.red_nueva_*'))


def test_png_danado_no_es_valido(tmp_path):
    p=tmp_path/'falso.png'
    p.write_bytes(b'Esto no es un PNG')
    assert not es_png_valido(p)
    assert not es_png_valido(tmp_path/'inexistente.png')


def test_menos_tramos_quita_laminas_anteriores(tmp_path):
    carpeta=tmp_path/'redes'
    pozos=[
        {'nombre':'A','abscisa':'0','rasante':'102','lomo_salida':'100.5'},
        {'nombre':'B','abscisa':'30','rasante':'101.5','lomo_entrada':'100.0','lomo_salida':'99.9'},
        {'nombre':'C','abscisa':'60','rasante':'101.0','lomo_entrada':'99.5'},
    ]
    tubos=[{'material':'PVC','red':'PLUVIAL','diametro_exterior_pulg':'8'}]*2
    generar_resultados_red(crear_tramos_desde_pozos(pozos,tubos),ParametrosZanja(),[],carpeta)
    assert (carpeta/'red_perfil_tramo_002.png').exists()
    generar_resultados_red(datos_validos(),ParametrosZanja(),[],carpeta)
    assert not (carpeta/'red_perfil_tramo_002.png').exists()
