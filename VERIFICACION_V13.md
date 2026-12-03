# Verificación de Perfil Vial Web V13

## Código de referencia

Se comparó `main.py`, `app/flujo_red.py` y `app/vista_cartera.py` con el ZIP de escritorio V10.9: los tres archivos son idénticos byte por byte. Los 14 archivos fuente de `app/`, los 11 de `perfil_vial/` y las dos plantillas `.docx` conservan exactamente los bytes del paquete web V12. Las correcciones se realizaron en `web_app/`, las pruebas y la documentación.

## Correcciones principales

- Una ficha por pozo; N pozos, N−1 tramos. Al ampliar la red se preservan las cotas de los pozos anteriores y se agrega un solo pozo por nuevo tramo.
- Primer pozo: salida; último: entrada; intermedios: lomo exterior de entrada y salida independientes. Un diámetro exterior por tramo y batea calculada automáticamente, según el conversor de escritorio. Modo alternativo para lomo y batea medidos.
- Se rechazan nombres duplicados, abscisas no crecientes, cotas requeridas ausentes y extremos compartidos incompatibles en registros antiguos.
- Interferencias con lomo y diámetro exterior; carteras completas con vistas de inicio y final; perfiles y secciones originales; interpolación PCHIP; exportaciones seleccionadas; historial y comparación descriptiva.

## Pruebas ejecutadas

`python -m pytest -q`: **148 passed, 1 skipped in 61.02s**. El entorno de prueba fue Python 3.13.5, no el Ubuntu/Python 3.11 del usuario. `node --check web_app/static/app.js`: sin errores. Se verificó adicionalmente el formulario con Chromium y peticiones ASGI en proceso, sin depender de la red: agregar pozo, conservar datos, cotas de entrada/salida, diámetro por tramo, cruce, POST real, tablas e historial.

Las pruebas HTTP sustituyen únicamente la generación de la memoria docxtpl por bytes de prueba (no se distribuyen esos resultados). Se verificó la estructura del DOCX individual de cartera, que usa python-docx. La memoria de cálculo con docxtpl sigue usando el generador y la plantilla originales; no pudo comprobarse en este entorno porque docxtpl no está instalado y no se pudo descargar. Es necesario comprobarla en Ubuntu. La prueba omitida tampoco se declara aprobada.

## Alcance

El motor de cálculo se conserva, pero la interfaz web no es idéntica visualmente a Flet: el cálculo vial original y el diseño se ejecutan juntos; el historial web es independiente y guarda automáticamente. Las secciones de diseño se dibujan bajo demanda; el PDF de referencia no contiene automáticamente cada estación, pero se puede exportar una selección de hasta 400 estaciones por operación. No se copiaron bases de datos locales, capturas privadas, credenciales ni resultados de prueba. No se ha publicado esta versión en GitHub ni en un servidor de internet.
