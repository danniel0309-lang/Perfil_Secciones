# Perfil Vial — Proyecto 02 de Programación II

**Aplicación de escritorio para ingeniería civil**  
**Universidad Distrital Francisco José de Caldas — Facultad Tecnológica**

**Repositorio oficial:** https://github.com/danniel0309-lang/Perfil_Secciones

> **Estado y alcance:** herramienta académica de procesamiento topográfico, visualización y prediseño geométrico. No reemplaza el diseño hidráulico, la revisión geotécnica ni la verificación normativa de una obra. Las cotas introducidas como mediciones de campo deben proceder del levantamiento; las cotas interpoladas o propuestas se identifican como calculadas.

## 1. Objetivo y problema de ingeniería

En obras viales y de redes de alcantarillado se manejan numerosas abscisas, cotas, secciones y cantidades que suelen procesarse manualmente o en hojas de cálculo. **Perfil Vial** reúne estos procesos en una interfaz de escritorio, permite revisar los resultados mediante gráficas técnicas, guardar proyectos y generar carteras e informes.

El proyecto conserva el núcleo original ejecutable desde la terminal y lo integra con una interfaz gráfica desarrollada en Python.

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
- Ingreso de cotas de rasante, lomo exterior y batea exterior, con diferenciación de entrada y salida.
- Material de tubería (PVC o concreto) y tipo de red (pluvial o residual).
- Cálculo de pendientes y diámetro **exterior** a partir de cotas de lomo y batea.
- Longitud efectiva por tubo configurable; valor inicial del modelo: **5,85 m**.
- Representación longitudinal de pozos, tuberías y cruces con otros servicios.
- Carteras teóricas de instalación **por tubo**, con cotas de lomo, batea y excavación; las mediciones de instalación en obra deben consignarse únicamente cuando existan.
- Cantidades geométricas aproximadas de zanja, material de cama y capas de pavimento.

**Limitaciones:** las advertencias de drenaje o interferencias no sustituyen la verificación hidráulica. El modelo no asigna automáticamente diámetros comerciales nominales ni presupuestos de obra.

## 3. Herramientas del curso y su aplicación

| Herramienta | Uso en el proyecto | Ubicación principal |
| --- | --- | --- |
| **Flet 1.0.4** | Formularios, botones, vistas, mensajes y navegación | `main.py` |
| **NumPy** | Procesamiento de arreglos numéricos de cotas y abscisas | `app/` y `perfil_vial/` |
| **SciPy** | Interpolación y métodos numéricos aplicados al prediseño geométrico | `app/modelo.py`, `app/rasante.py` |
| **Matplotlib** | Perfiles y secciones con ejes, unidades y leyendas | `app/` y `perfil_vial/` |
| **SQLite** | Guardar, listar, recuperar y eliminar proyectos y cálculos | `app/db.py` |
| **docxtpl** | Memoria de cálculo Word desde plantilla, tablas e imagen | `app/memoria.py`, `plantillas/memoria.docx` |
| **pytest** | Pruebas automatizadas de las funciones de cálculo | `tests/` |
| **Git / GitHub** | Historial de cambios y publicación del repositorio | Rama `main` |

La interfaz está separada del cálculo, de las consultas SQL y de la generación de informes. El archivo `app/db.py` crea las tablas relacionadas `proyectos` y `calculos` mediante `CREATE TABLE IF NOT EXISTS` y emplea consultas parametrizadas.

## 4. Requisitos técnicos e instalación desde cero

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

**Ejecutar las pruebas:**

```bash
python -m pytest -q
```

La cantidad de pruebas aprobadas debe comprobarse en el equipo que ejecuta la versión entregada; no se presupone un resultado de prueba.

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

El método numérico usa interpolación de cotas dentro del tramo medido, evitando presentar valores extrapolados como observaciones. Las cantidades de obra son aproximaciones geométricas que necesitan revisión antes de uso constructivo.

## 8. Evidencias para la entrega

### Capturas de pantalla de la aplicación

**Diseño vial y sección transversal**

![Interfaz de diseño vial](examples/capturas/diseno_vial.png)

**Perfil longitudinal de alcantarillado**

![Interfaz de redes de alcantarillado](examples/capturas/alcantarillado.png)

> Estas imágenes deben ser capturas **reales de la versión entregada**, guardadas con los nombres anteriores antes de publicar el README.

### Memoria de cálculo de ejemplo

[Consultar la memoria Word generada por la aplicación](examples/memoria_ejemplo.docx).

> Publicar el documento auténtico generado con `app/memoria.py` y `plantillas/memoria.docx` a partir de datos de demostración.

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
│   └── memoria_ejemplo.docx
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
- El programa conserva la distinción entre datos de entrada, cálculos y mediciones reales de instalación.

## 11. Autores y referencias

*DAniel Bermudez Cod 20262579053 Sebastian Rodriguez 25261579003.

**Referencias técnicas y de software:**

- [Python](https://docs.python.org/3/)
- [NumPy](https://numpy.org/doc/)
- [SciPy](https://docs.scipy.org/doc/scipy/)
- [Matplotlib](https://matplotlib.org/stable/)
- [Flet](https://flet.dev/docs/)
- [docxtpl](https://docxtpl.readthedocs.io/)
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
