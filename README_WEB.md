# Perfil Vial Web V13 · FastAPI (versión completa)

Complemento del proyecto de Programación II de la Universidad Distrital. 
La versión web se integra en el repositorio principal y conserva la aplicación de escritorio Flet y el núcleo CLI.

**Demostración pública:** [https://perfil-vial.onrender.com](https://perfil-vial.onrender.com) · [API REST /docs](https://perfil-vial.onrender.com/docs).

**Documentación general, autores y galería:** [README.md](README.md).

## ¿Qué integra la página?

**Diseño vial.** Cargar el levantamiento CSV original, indicar semianchos izquierdo
/ derecho (no se infieren), intervalo automático según la menor separación entre cotas medidas, editable para interpolación, pendiente transversal
(dos aguas o a un solo costado), espesores de asfalto/base/subbase/rajón,
registros de sumideros (rejilla, abscisa, costado), tres rasantes BV IZQ/EJE/BV DER,
perfiles de costados existente/proyecto, cortes/rellenos, volúmenes, cantidades,
control de drenaje y **sección transversal elegible en cualquier abscisa medida**
con las capas, pendientes y cotas rotuladas.

**Alcantarillado.** Una sola ficha por pozo. Con N pozos se crean N−1 tramos;
al añadir un tramo se añade UN pozo. El inicial tiene SALIDA, el último ENTRADA
y los intermedios tienen ambas conexiones independientes. Nombre, abscisa y
rasante se registran una sola vez. Se solicita LOMO exterior por conexión y
diámetro exterior en pulgadas por tramo, tal como en Flet V10.9; las bateas
se calculan con el conversor original `app/formularios.py`. Existe un modo
alternativo explícito para lomo y batea medidos en ambos extremos (no se
selecciona diámetro comercial). Materiales PVC/concreto,
red pluvial/residual, cruces con agua/gas/telefonía y otras redes, cantidades de
zanja/cama/pavimento, pendiente longitudinal, láminas generales y por tramo y
cartera **por tubo**: lomo, batea, cama, fondo excavación y profundidad inicial/final.
Las mediciones de instalación en obra no se inventan: se dejan sin diligenciar.

**Resultados.** Galería de PNG, ampliación de láminas, navegación de secciones,
consulta de carteras CSV con scroll, paginación y búsqueda, descarga de CSV,
Excel de todas las carteras, PDF de las láminas de referencia, Word de memoria
de cálculo y ZIP completo. Las secciones de cualquier abscisa se pueden
visualizar y descargar bajo demanda; el PDF/ZIP automático trae láminas de
referencia para evitar operaciones excesivamente lentas en VirtualBox. El selector
**Exportar láminas seleccionadas / todas las abscisas** permite marcar todas y
descargar PDF o ZIP bajo demanda (hasta 400 estaciones por selección; en proyectos
grandes, hacerlo por grupos). También hay zoom, exportación individual CSV/XLSX/DOCX
y vistas de cotas de inicio y final con las columnas de V10.9.

**Historial.** Guardar, consultar, modificar, comparar y borrar cálculos con API REST.
La base SQLite web se crea en `datos/perfil_web.db`, separada de la de Flet.

## 1. Instalación limpia en Ubuntu (Python 3.11)

Desde una terminal de Ubuntu, clonar el repositorio si aún no se dispone de él:

```bash
git clone https://github.com/danniel0309-lang/Perfil_Secciones.git
cd Perfil_Secciones
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements_web.txt
```

Si ya se dispone del repositorio con V13 y de `.venv`, basta con activar el entorno e instalar las dependencias web. No copiar bases de datos ni salidas de usuario.

## 2. Iniciar la aplicación web

Con `.venv` activado y estando en la raíz del proyecto:

```bash
python -m uvicorn web_app.api:app --host 127.0.0.1 --port 8000
```

Abre **otra terminal** con `Ctrl + Alt + T` y ejecuta:

```bash
xdg-open http://127.0.0.1:8000/
```

Documentación API automática: `http://127.0.0.1:8000/docs`.

El servidor debe mantenerse abierto mientras utilices la página. Para detenerlo,
usa `Ctrl + C` en la terminal que lo ejecuta. No ejecutes `python main.py`
para la web: ese comando abre la aplicación de escritorio Flet.

## 3. Demostración completa

1. Abre **Diseño vial** y pulsa «Usar CSV de ejemplo académico».
2. Indica semiancho IZQ `2` m y DER `2` m. Los otros campos pueden conservar
   sus valores iniciales para el ejercicio ilustrativo.
3. Pulsa «Calcular vía y generar memoria» y comprueba los perfiles, la galería,
   la selección por abscisa y la **cartera vial**.
4. Descarga Excel, PDF, Word y ZIP. La memoria Word requiere `docxtpl`.
5. Abre **Alcantarillado** y pulsa «Ejemplo ilustrativo de 3 pozos». Comprueba las tres fichas y los dos tramos, con entradas y salidas distintas en PZ2.
6. Pulsa «Calcular red, perfil y carteras»; revisa PZ1→PZ2 y PZ2→PZ3,
   las cotas de lomo y batea, fondo, tubos de longitud efectiva 5,85 m y
   las láminas individuales por tramo.
7. Prueba el **Historial**: guardar, abrir, modificar y eliminar.

Los ejemplos son **SINTÉTICOS**; no corresponden a mediciones reales de obra.

## 4. Verificar la versión y ejecutar pruebas

En otra terminal, desde el proyecto y con `.venv` activado:

```bash
python -m pytest -q tests/test_web_fastapi.py tests/test_web_v12_integral.py tests/test_web_v13_pozos.py
python -m pytest -q
```

El segundo comando ejecuta también las pruebas de escritorio, por lo que
requiere instalar las dependencias de `requirements.txt` (incluyendo Flet).
Las pruebas automáticas de la API sustituyen el renderizado Word por una marca
sintética; **comprueba la generación real del Word en Ubuntu** descargando
`memoria_obra.docx`, abriéndolo y verificando datos, tabla y gráfica.

## 5. Compartir por INTERNET con ngrok (como en clase)

**Antes de publicar:** utiliza una clave de acceso **diferente del token de GitHub**.
No compartas el token de GitHub ni lo escribas en el código:

```bash
cd ~/Descargas/Perfil_Secciones-main
source .venv/bin/activate
export WEB_ACCESS_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(20))')"
echo "Clave para introducir en la interfaz: $WEB_ACCESS_KEY"
python -m uvicorn web_app.api:app --host 127.0.0.1 --port 8000
```

En otra terminal con **ngrok previamente instalado y autenticado**:

```bash
ngrok http 8000
```

Ngrok mostrará una URL pública `https://...ngrok-free.app` (la URL exacta
la asigna ngrok). Compártela solo con quien deba revisar el proyecto.
Al abrirla, se muestra el campo **Clave de acceso**; ingresa la clave
creada en Ubuntu. La URL dejará de funcionar cuando el túnel o Ubuntu
se detengan. Una clave simple de demostración **no es un sistema multiusuario**
ni sustituye HTTPS, control de permisos y auditoría en un despliegue real.

### 5.1. Alojamiento en Render (entrega web)

La versión V13 se encuentra desplegada como servicio web `perfil-vial` en el plan gratuito de Render, desde la rama `main` del repositorio. No requiere que Ubuntu, FastAPI local o ngrok estén ejecutándose.

| Parámetro | Configuración aplicada |
|---|---|
| Runtime | Python |
| `PYTHON_VERSION` | `3.11.9` |
| `MPLBACKEND` | `Agg` |
| Build command | `pip install -r requirements_web_cloud.txt` |
| Start command | `python -m uvicorn web_app.api:app --host 0.0.0.0 --port $PORT` |
| `WEB_ACCESS_KEY` | Vacía, para demostración pública |
| URL | https://perfil-vial.onrender.com |
| Plan / región | Free / Virginia |

Render confirmó el estado `live` del commit `9c44ca6` y una respuesta HTTP 200 el 3 de diciembre de 2026. La instalación de dependencias fue exitosa. El plan gratuito puede suspender el servicio por inactividad y perder datos del disco efímero; al volver a recibir una visita se reactiva. La base de demostración es independiente del computador local y compartida entre visitantes. No cargar datos privados, no confiar en el historial como almacenamiento permanente y descargar los resultados necesarios.

Ngrok queda documentado como alternativa de clase para publicar temporalmente un servidor local, no como requisito para usar Render.

## 6. Fundamentos, separación de responsabilidades y API REST

```text
Navegador (HTML + CSS + JavaScript)
                │ fetch / JSON / FormData
                ▼
         FastAPI (web_app/api.py)
                │ validaciones Pydantic
                ├────── app/ + perfil_vial/ (NumPy/SciPy/Matplotlib)
                ├────── app/memoria_obra.py (docxtpl/Word)
                └────── web_app/db_web.py (SQLite / consultas ?)
```

- `GET /api/estado`: estado del servidor.
- `POST /api/calculos/via` o `/api/calculos/via/ejemplo`: cálculos viales.
- `POST /api/calculos/red`: cálculo de alcantarillado.
- `GET /api/calculos`: buscar y listar historial.
- `GET /api/calculos/{id}`: recuperar un cálculo.
- `PUT /api/calculos/{id}`: recalcular un proyecto con cambios.
- `DELETE /api/calculos/{id}`: eliminar un registro.
- `GET /api/calculos/{id}/imagenes`: seleccionar láminas disponibles.
- `GET /api/calculos/{id}/imagenes/{nombre}`: imagen PNG.
- `GET /api/calculos/{id}/secciones/{indice}.png`: sección vial bajo demanda.
- `GET /api/calculos/{id}/tablas/{nombre}`: cartera CSV paginada y filtrada (`vista=inicio`, `final`, `cotas` o `completa`, según la cartera).
- `POST /api/calculos/{id}/exportar-laminas`: selección de imágenes y estaciones en PDF o ZIP.
- `GET /api/calculos/{id}/exportar-tabla/{nombre}`: cartera individual XLSX o DOCX.
- `GET /api/calculos/{id}/archivos/{nombre}`: descargas seguras desde ZIP.

Los cálculos siguen siendo **preliminares y geométricos**. No incluye diseño
hidráulico, chequeo legal de normas, estabilidad de taludes ni planificación
de obra definitiva. Las cantidades se estiman a partir de las capas y datos
introducidos. La web no asigna diámetros comerciales ni modifica cotas de
levantamiento.

## 7. Archivos principales

| Ruta | Función |
|---|---|
| `web_app/api.py` | REST, validación, descargas, galerías y tablas |
| `web_app/servicios.py` | Adaptadores al motor original; no modifica fórmulas |
| `web_app/modelos.py` | Validaciones con Pydantic |
| `web_app/db_web.py` | Persistencia de historial web con SQLite |
| `web_app/exportaciones.py` | Excel y PDF de resultados reales |
| `web_app/static/index.html` | Formularios de la web |
| `web_app/static/estilos.css` | Diseño visual de la página |
| `web_app/static/app.js` | Navegación, API, galería, carteras y formularios |
| `app/` y `perfil_vial/` | **Motor de cálculo completo V10.9** |
| `main.py` | Aplicación Flet original, conservada |
| `plantillas/` | Plantillas Word existentes |
| `tests/` | Pruebas automáticas de ambos módulos y de la API |

## 8. Seguridad, datos y alcance de la entrega

- Los archivos resultantes se almacenan en SQLite como un ZIP por cálculo;
  la base **no** se comparte con Flet.
- Los archivos de trabajo se generan en directorios temporales; el servidor
  solo entrega nombres permitidos de archivos del ZIP.
- Activa `WEB_ACCESS_KEY` antes de publicar por ngrok si utilizas datos privados; la demostración de Render se configuró sin clave y debe utilizar solo datos de ejemplo. Una clave compartida no constituye aislamiento multiusuario.
- No subas `.venv/`, bases `.db`, claves ni salidas de usuario a GitHub.
- Las gráficas representadas son del modelo real calculado por Python.
- Si necesitas mostrar documentos auténticos, los ejemplos de `examples/`
  son académicos y no sustituyen registros de obra.

## 9. Verificación y limitaciones conocidas

Las pruebas de API verifican respuestas HTTP, persistencia, gráficas PNG, carteras CSV, PDF y Excel. El informe [VERIFICACION_V13.md](VERIFICACION_V13.md) documenta 148 pruebas aprobadas y una omitida durante la elaboración en Python 3.13.5. Las pruebas HTTP sustituyen la memoria docxtpl por bytes de prueba: debe comprobarse el Word auténtico en el entorno de entrega. Render instaló docxtpl y las demás dependencias correctamente; esto por sí solo no certifica todas las exportaciones.

El autor comprobó el funcionamiento de la aplicación web alojada y aportó las [capturas de resultados](README.md#galería-de-la-tercera-entrega-fastapi-v13). La ejecución integral final en Ubuntu y la validación específica de todas las exportaciones son comprobaciones separadas.

**Referencias:** presentación del profesor `06-backend-fastapi.zip` (FastAPI,
HTTP y arquitectura web), documentación de FastAPI, Python, NumPy, SciPy,
Matplotlib, SQLite y docxtpl.

### Diferencias respecto de Flet

El código `main.py` y los motores de cálculo originales permanecen intactos. La página integra la generación de perfiles originales y diseño en una sola operación; el historial web guarda automáticamente y es independiente. Las secciones de proyecto se dibujan bajo demanda y pueden seleccionarse para exportarlas en grupos. La versión no es una copia pixel a pixel de la GUI de escritorio. No se afirma que todos los flujos visuales estén validados en Firefox/VirtualBox.
