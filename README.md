# Perfil Vial — Proyecto 02 de Programación II

**Aplicación de terminal, escritorio y web para ingeniería civil**  
**Universidad Distrital Francisco José de Caldas — Facultad Tecnológica**

**Repositorio oficial:** https://github.com/danniel0309-lang/Perfil_Secciones  
**Aplicación web V13:** [Abrir Perfil Vial](https://perfil-vial.onrender.com) · [Documentación de la API](https://perfil-vial.onrender.com/docs)  
**Guía web completa:** [README_WEB.md](README_WEB.md)

> La demostración en Render es gratuita, pública y no requiere clave de acceso. Funciona independientemente del computador de los autores. La primera visita después de un período de inactividad puede tardar mientras se reactiva. El historial es compartido y temporal: no cargar datos privados ni usarlo como archivo permanente de una obra.

## Evolución del proyecto: tres entregas

| Entrega | Modalidad | Versión o referencia publicada | Evidencia |
|---|---|---|---|
| 01 | CLI: terminal Linux | `e30e107` | [Código de la primera entrega](https://github.com/danniel0309-lang/Perfil_Secciones/tree/e30e107) |
| 02 | GUI: escritorio Flet | V10.9 · `da583f1` | [Código de la segunda entrega](https://github.com/danniel0309-lang/Perfil_Secciones/tree/da583f1) |
| 03 | Web: FastAPI, HTML, CSS y JavaScript | V13 · `9c44ca6` | [Código de la tercera entrega](https://github.com/danniel0309-lang/Perfil_Secciones/tree/9c44ca6) · [Demostración](https://perfil-vial.onrender.com) |

La rama `main` integra las tres modalidades y conserva el motor de cálculo original. Los commits de referencia identifican los hitos de código, no sustituyen el historial completo del repositorio.

> **Estado y alcance:** herramienta académica de procesamiento topográfico, visualización y prediseño geométrico. No reemplaza el diseño hidráulico, la revisión geotécnica ni la verificación normativa de una obra. Las cotas introducidas como mediciones de campo deben proceder del levantamiento; las cotas interpoladas o propuestas se identifican como calculadas.

## 1. Objetivo y problema de ingeniería

En obras viales y de redes de alcantarillado se manejan numerosas abscisas, cotas, secciones y cantidades que suelen procesarse manualmente o en hojas de cálculo. **Perfil Vial** reúne estos procesos en interfaces de escritorio y web, permite revisar los resultados mediante gráficas técnicas, guardar proyectos y generar carteras e informes.

El proyecto conserva el núcleo original ejecutable desde la terminal, la interfaz Flet de escritorio y una aplicación web FastAPI que reutiliza los módulos de cálculo, con historial SQLite independiente.

## 2. Funcionalidades

### A. Diseño vial

- Lectura y validación de levantamientos topográficos en archivos CSV, con una sección transversal por abscisa.
- Perfiles longitudinales del terreno y secciones transversales por estación.
- Visualización de cotas de **borde de vía izquierdo (BV IZQ), eje (EJE) y borde de vía derecho (BV DER)**.
- Prediseño de rasantes y comparación entre geometría original y propuesta, conservando las cotas extremas previstas por el modelo.
- Semianchos desde el eje hacia cada borde, pendientes transversales y espesores configurables de asfalto, base, subbase y rajón.
- Carteras de cotas, pendientes y puntos que requieren revisión de drenaje.
- Registro de sumideros con ubicación y cota de rejilla.
- Cálculo geométrico aproximado de áreas de corte/relleno, volúmenes entre secciones y cantidades de capas.
- Exportación de gráficas y datos a los formatos habilitados en la interfaz.

### B. Redes de alcantarillado

- Creación de **tramos independientes entre pozos de inspección**, identificados por nombre y abscisa.
- Ingreso de cotas de rasante y conexiones de entrada y salida independientes. La web permite registrar lomo exterior y diámetro exterior por tramo, o ingresar lomo y batea medidos para deducir el diámetro. Con N pozos se generan N−1 tramos.
- Material de tubería (PVC o concreto) y tipo de red (pluvial o residual).
- Cálculo de pendientes y conversión geométrica entre lomo, batea y diámetro **exterior**, sin asignar diámetros comerciales nominales.
- Longitud efectiva por tubo configurable; valor inicial del modelo: **5,85 m**.
- Representación longitudinal de pozos, tuberías y cruces con otros servicios.
- Carteras teóricas de instalación **por tubo**, con cotas de lomo, batea y excavación; las mediciones de instalación en obra deben consignarse únicamente cuando existan.
- Cantidades geométricas aproximadas de zanja, material de cama y capas de pavimento.

**Limitaciones:** las advertencias de drenaje o interferencias no sustituyen la verificación hidráulica. El modelo no asigna automáticamente diámetros comerciales nominales ni presupuestos de obra.

### C. Aplicación web V13

- Formularios de diseño vial y redes, galería con ampliación de imágenes y selección de secciones por abscisa.
- Carteras paginadas, filtradas y descargables; exportaciones PNG, CSV, XLSX, PDF, DOCX y ZIP según la vista.
- Historial automático independiente de Flet, con consulta, modificación, comparación y eliminación de cálculos.
- API REST con validación Pydantic; documentación interactiva mediante `/docs`.
- Selección de láminas y exportación por grupos (hasta 400 estaciones por operación).

## 3. Herramientas del curso y su aplicación

| Herramienta | Uso en el proyecto | Ubicación principal |
| --- | --- | --- |
| **Flet 1.0.4** | Formularios, botones, vistas, mensajes y navegación | `main.py` |
| **NumPy** | Procesamiento de arreglos numéricos de cotas y abscisas | `app/` y `perfil_vial/` |
| **SciPy** | Interpolación y métodos numéricos aplicados al prediseño geométrico | `app/modelo.py`, `app/rasante.py` |
| **Matplotlib** | Perfiles y secciones con ejes, unidades y leyendas | `app/` y `perfil_vial/` |
| **SQLite** | Guardar, listar, recuperar y eliminar proyectos y cálculos | `app/db.py` |
| **docxtpl** | Memoria de cálculo Word desde plantilla, tablas e imagen | `app/memoria.py`, `plantillas/memoria.docx` |
| **FastAPI / Uvicorn** | API REST y servidor HTTP | `web_app/api.py` |
| **Pydantic** | Validación de datos web | `web_app/modelos.py` |
| **HTML / CSS / JavaScript** | Formularios, navegación, solicitudes HTTP y presentación de resultados | `web_app/static/` |
| **SQLite web** | Historial independiente, CRUD con consultas parametrizadas | `web_app/db_web.py` |
| **openpyxl / python-docx** | Exportaciones de carteras y resultados | `web_app/exportaciones.py` |
| **Render** | Alojamiento de la aplicación web | [Demostración](https://perfil-vial.onrender.com) |
| **pytest** | Pruebas automatizadas de las funciones de cálculo | `tests/` |
| **Git / GitHub** | Historial de cambios y publicación del repositorio | Rama `main` |

La interfaz está separada del cálculo, de las consultas SQL y de la generación de informes. El archivo `app/db.py` crea las tablas relacionadas `proyectos` y `calculos` mediante `CREATE TABLE IF NOT EXISTS` y emplea consultas parametrizadas.

### Arquitectura web

```text
Navegador (HTML/CSS/JavaScript)
    │ HTTP / JSON / FormData
    ▼
FastAPI + Pydantic (web_app/)
    ├── Motor de cálculo (app/ y perfil_vial/)
    ├── SQLite web (historial)
    └── Matplotlib / docxtpl / exportaciones
```

Las operaciones REST incluyen GET (consulta), POST (crear cálculo), PUT (actualizar) y DELETE (eliminar). El catálogo de rutas está en [README_WEB.md](README_WEB.md#6-fundamentos-separación-de-responsabilidades-y-api-rest).

## 4. Requisitos técnicos e instalación desde cero

### Terminal y escritorio Flet

Se recomienda **Python 3.11**. Las versiones concretas de las bibliotecas están fijadas en `requirements.txt`. Los comandos siguientes se ejecutan en una terminal de Ubuntu.

```bash
git clone https://github.com/danniel0309-lang/Perfil_Secciones.git
cd Perfil_Secciones
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

La aplicación utiliza Flet Desktop; requiere un sistema con entorno gráfico. Al iniciar, la base de datos de trabajo se prepara automáticamente en `datos/perfil_vial.db`.

Para abrir la aplicación más adelante desde la carpeta del proyecto:

```bash
source .venv/bin/activate
python main.py
```

### Aplicación web local

Desde la raíz del repositorio y con el entorno virtual activado:

```bash
python -m pip install -r requirements_web.txt
python -m uvicorn web_app.api:app --host 127.0.0.1 --port 8000
```

Abrir `http://127.0.0.1:8000` en el navegador. Documentación REST: `http://127.0.0.1:8000/docs`. Detener con `Ctrl+C`. Para usar la versión alojada no se requiere instalar Python ni mantener abierto el servidor local.

**Ejecutar las pruebas de las tres modalidades:**

Instalar ambos archivos de dependencias en el entorno virtual (Flet requiere entorno gráfico para la interfaz):

```bash
python -m pip install -r requirements.txt -r requirements_web.txt
```

```bash
python -m pytest -q
```

La cantidad de pruebas aprobadas debe comprobarse en el equipo que ejecuta la versión entregada; no se presupone un resultado de prueba. El informe [VERIFICACION_V13.md](VERIFICACION_V13.md) registra 148 aprobadas y 1 omitida en Python 3.13.5 durante la elaboración de V13, con sustitución del renderizado docxtpl en las pruebas HTTP. Ese resultado histórico no equivale a una nueva ejecución de toda la suite en Ubuntu ni a una comprobación de cada exportación real en Render.

El 3 de diciembre de 2026, Render registró el despliegue `live` del commit `9c44ca6` y una respuesta `GET /` con HTTP 200. El funcionamiento web fue comprobado por el autor y las capturas de resultados se presentan en la galería. La validación completa de la memoria Word y la nueva ejecución integral deben contrastarse con las pruebas finales de entrega.

## 5. Uso paso a paso

### Diseño vial

1. Abrir **Diseño Vial** y seleccionar un archivo CSV topográfico.
2. Calcular los perfiles y secciones originales.
3. Ingresar los semianchos, pendientes y espesores de capas necesarios para el prediseño.
4. Calcular la geometría propuesta y revisar gráficamente **BV IZQ, EJE y BV DER**.
5. Revisar carteras, volúmenes geométricos y advertencias de drenaje.
6. Exportar los resultados requeridos.

### Alcantarillado

1. Entrar en **Redes de Alcantarillado**.
2. Registrar cada par de pozos y los datos de entrada/salida del tramo.
3. Especificar rasante, lomo exterior, batea exterior, material y parámetros de zanja.
4. Registrar cruces con otras redes, únicamente cuando se cuente con datos válidos.
5. Calcular y revisar el perfil longitudinal y las **cotas por tubo** en la cartera.
6. Exportar los resultados necesarios.

### Historial y memoria Word

- **Historial:** guardar un proyecto, buscarlo, reabrirlo y consultar sus resultados sin depender de la carpeta temporal de salida.
- **Memoria de cálculo:** generar desde la interfaz un documento `.docx` con información del proyecto, resultados y gráfica técnica.

## 6. Archivo de entrada

Cada fila del CSV contiene una abscisa y las cotas transversales de izquierda a derecha. Ejemplo **sintético**:

```csv
Abscisa,PAR,SAR,BV,EJE,BV,SAR,PAR
K0+000,2539.719,2539.878,2539.961,2540.000,2539.960,2539.879,2539.717
K0+020,2540.085,2540.247,2540.325,2540.367,2540.327,2540.250,2540.086
```

Para una demostración completa se dispone de `examples/secciones_ejemplo.csv`.

No deben interpretarse esos datos ficticios como un levantamiento ejecutado en una obra real.

## 7. Fundamentos matemáticos y validación

**Pendiente geométrica de tubería, con abscisas crecientes en el sentido de avance:**

$$
i(\%)=\frac{z_{\text{batea,inicio}}-z_{\text{batea,fin}}}
{x_{\text{fin}}-x_{\text{inicio}}}\times100
$$

**Diámetro exterior inferido de las cotas del tubo:**

$$
D_{\mathrm{ext}}=z_{\text{lomo ext}}-z_{\text{batea ext}}
$$

**Conversión de metros a pulgadas:**

$$
D_{\mathrm{ext}}\;[\mathrm{pulg}]=\frac{D_{\mathrm{ext}}\;[\mathrm m]}{0.0254}
$$

**Volumen geométrico entre secciones por el método de áreas extremas:**

$$
V=\frac{A_1+A_2}{2}L
$$

En estas expresiones las cotas y distancias están en metros, las áreas en m² y los volúmenes en m³.

**Comprobación manual ilustrativa, con datos ficticios:** si la batea baja de 100,00 m a 99,50 m en una distancia de 10,00 m, la pendiente es `(100,00 - 99,50)/10,00 × 100 = 5,00 %`. Esta cuenta sirve para comprobar la fórmula, no afirma que se haya ejecutado sobre un caso real ni sobre un test específico.

El motor utiliza `PchipInterpolator` de SciPy para interpolación dentro del intervalo medido (`app/modelo.py`) y optimización cuadrática con SLSQP y restricciones lineales para el prediseño de rasante con extremos fijos (`app/rasante.py`). Las interpolaciones no constituyen observaciones topográficas. Las cantidades de obra son aproximaciones geométricas que necesitan revisión antes de uso constructivo.

## 8. Evidencias para la entrega

### Capturas de pantalla de la aplicación

**Diseño vial y sección transversal**

![Interfaz de diseño vial](examples/capturas/diseno_vial.png)

**Perfil longitudinal de alcantarillado**

![Interfaz de redes de alcantarillado](examples/capturas/alcantarillado.png)

Las evidencias de escritorio se conservan en `examples/capturas/`. Las evidencias web se incorporan en la galería al final de este documento.

### Memoria de cálculo de ejemplo

[Consultar la memoria Word generada por la aplicación](examples/memoria_ejemplo.docx).

La memoria de escritorio de ejemplo se conserva como evidencia académica; no se sustituye por una salida simulada.

## 9. Organización del código

```text
Perfil_Secciones/
├── main.py                  # Aplicación de escritorio Flet
├── app/                     # Cálculo, gráficos, DB e informes
│   ├── modelo.py
│   ├── rasante.py
│   ├── transversal.py
│   ├── alcantarillado.py
│   ├── lamina_alcantarillado.py
│   ├── db.py
│   ├── memoria.py
│   └── memoria_obra.py
├── perfil_vial/             # Motor original por terminal
├── plantillas/              # Plantillas Word .docx
├── tests/                   # Pruebas pytest
├── examples/                # CSV y evidencias públicas
│   ├── secciones_ejemplo.csv
│   ├── capturas/
│   │   ├── diseno_vial.png
│   │   └── alcantarillado.png
│   ├── capturas_web/        # Evidencias web y láminas
│   └── memoria_ejemplo.docx
├── web_app/                 # Aplicación web V13
│   ├── api.py
│   ├── modelos.py
│   ├── servicios.py
│   ├── db_web.py
│   ├── exportaciones.py
│   └── static/              # HTML, CSS y JavaScript
├── requirements_web.txt
├── requirements_web_cloud.txt
├── README_WEB.md
├── VERIFICACION_V13.md
├── requirements.txt
├── pyproject.toml
├── .gitignore
└── README.md
```

**Ejecución opcional del núcleo original por terminal:**

```bash
python -m perfil_vial examples/secciones_ejemplo.csv -o salida
```

El motor original transforma datos CSV en perfiles y secciones. El historial de commits documenta la evolución desde el primer programa de terminal hasta la interfaz gráfica y los nuevos módulos.

## 10. Control de versiones, datos y seguridad

- `main` es la rama usada para la entrega.
- No se suben `.venv/`, `__pycache__/`, la base de datos local, las salidas automáticas ni credenciales.
- El archivo `.gitignore` documenta estas exclusiones.
- Las capturas y el Word situados en `examples/` son evidencias **deliberadas para la entrega**, no salidas masivas del programa.
- La base SQLite web local (`datos/perfil_web.db`) es independiente de la de Flet. En Render gratuito el almacenamiento es efímero; los visitantes pueden consultar, modificar y eliminar registros de demostración. Descargar las salidas necesarias y no ingresar información confidencial.
- En un despliegue privado, `WEB_ACCESS_KEY` habilita la protección básica; no sustituye un sistema multiusuario. No versionar secretos.
- El programa conserva la distinción entre datos de entrada, cálculos y mediciones reales de instalación.

## 11. Autores y referencias

| Integrante | Código académico |
| --- | --- |
| Daniel Bermúdez | 20262579053 |
| Sebastián Rodríguez | 25261579003 |

**Referencias técnicas y de software:**

- [Python](https://docs.python.org/3/)
- [NumPy](https://numpy.org/doc/)
- [SciPy](https://docs.scipy.org/doc/scipy/)
- [Matplotlib](https://matplotlib.org/stable/)
- [Flet](https://flet.dev/docs/)
- [docxtpl](https://docxtpl.readthedocs.io/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLite](https://sqlite.org/docs.html)
- [Render](https://render.com/docs/deploy-fastapi)
- Material de clase `06-backend-fastapi.zip` (API REST y arquitectura web).
- Guía «Proyecto 02: Aplicación de escritorio para ingeniería civil», Programación II, Universidad Distrital.
- Los programas AutoLISP del proyecto inicial se conservan en `referencia_autolisp/` como antecedente técnico.

**Observación:** el contenido del repositorio documenta la implementación; no constituye certificación de conformidad normativa o aceptación de resultados constructivos.

## Galería adicional de resultados

Las siguientes capturas muestran diferentes funciones de
la aplicación Perfil Vial.

### Diseño vial — Captura 1
![Diseño vial 1](examples/capturas/diseno_vial_1.png)

### Diseño vial — Captura 2
![Diseño vial 2](examples/capturas/diseno_vial_2.png)

### Diseño vial — Captura 3
![Diseño vial 3](examples/capturas/diseno_vial_3.png)

### Diseño vial — Captura 4
![Diseño vial 4](examples/capturas/diseno_vial_4.png)

### Diseño vial — Captura 5
![Diseño vial 5](examples/capturas/diseno_vial_5.png)

## Galería de la tercera entrega: FastAPI V13

Capturas de resultados aportadas para la entrega y láminas generadas por el programa. Son evidencias de demostración académica; no certifican datos reales de obra.

### Perfil longitudinal de las tres rasantes: BV IZQ, EJE y BV DER

![Perfil longitudinal de las tres rasantes: BV IZQ, EJE y BV DER](examples/capturas_web/perfil_tres_rasantes.png)

### Perfil longitudinal y zonas de revisión de drenaje

![Perfil longitudinal y zonas de revisión de drenaje](examples/capturas_web/perfil_terreno.png)

### Perfil existente y propuesto del costado derecho

![Perfil existente y propuesto del costado derecho](examples/capturas_web/perfil_costado_derecho.png)

### Comparación de rasante del eje con el terreno

![Comparación de rasante del eje con el terreno](examples/capturas_web/rasante_corte_relleno.png)

### Sección transversal con capas y cotas

![Sección transversal con capas y cotas](examples/capturas_web/seccion_pavimento.png)

### Resumen de cantidades y parámetros viales

![Resumen de cantidades y parámetros viales](examples/capturas_web/cantidades_viales.png)

### Cartera de cotas existentes y propuestas

![Cartera de cotas existentes y propuestas](examples/capturas_web/cartera_vial.png)

### Vista web del perfil longitudinal de tres pozos

![Vista web del perfil longitudinal de tres pozos](examples/capturas_web/perfil_red_web.png)

### Cartera teórica de instalación por tubo

![Cartera teórica de instalación por tubo](examples/capturas_web/cartera_tuberia.png)

### Lámina técnica de dos pozos

![Lámina técnica de dos pozos](examples/capturas_web/lamina_dos_pozos.png)

### Lámina técnica de tres pozos

![Lámina técnica de tres pozos](examples/capturas_web/lamina_tres_pozos.png)
