# 📊 Dashboard EDA universal

Aplicación en **Streamlit + pandas + Plotly** que funciona con **cualquier archivo CSV o Excel**:
lo carga, diagnostica su calidad, lo limpia (de forma automática o paso a paso) y lo convierte
en un dashboard interactivo.

> En un proyecto de Inteligencia Artificial, preparar y limpiar los datos ocupa la mayor parte del
> tiempo. Un modelo entrenado con datos sucios aprende errores: *basura entra, basura sale*.
> Esta herramienta te ayuda a ver, entender y corregir esos problemas antes de entrenar cualquier modelo.

---

## 🚀 Cómo ejecutarla

### Opción A: GitHub Codespaces (sin instalar nada)
1. En el repositorio, haz clic en **Code → Codespaces → Create codespace on main**.
2. Espera a que se instalen las librerías (verás `✅ Librerías instaladas`).
3. El dashboard se abre solo en una pestaña. Si no aparece, ve a la pestaña **Puertos** y abre el `8501`.

### Opción B: en tu computador
```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## 🗂️ Estructura del proyecto

```
dashboard-csv-universal/
├── tema.py                 ← 🎨 colores, fuente y textos (¡empieza por aquí!)
├── app.py                  ← la interfaz (pestañas, filtros, botones)
├── utils/
│   ├── carga.py            ← lee CSV/Excel y detecta el tipo de cada columna
│   ├── diagnostico.py      ← nulos, duplicados, atípicos y sugerencias
│   ├── limpieza.py         ← operaciones de limpieza (generan código pandas)
│   ├── graficos.py         ← estilo y constructor de gráficos (genera código Plotly)
│   └── reporte_pdf.py      ← reporte PDF del análisis exploratorio
├── datasets/               ← 4 datasets "sucios" para practicar
├── requirements.txt
└── .devcontainer/          ← configuración de Codespaces
```

**Idea clave:** cada acción de limpieza **genera código pandas** y la app **ejecuta ese mismo código**.
Por eso, al final puedes descargar un script `.py` que repite toda tu limpieza en Colab o en cualquier computador.

---

## 🎨 Personaliza el diseño con `tema.py` (con ChatGPT gratis)

Todo lo visual está en **un solo archivo corto: `tema.py`**. No necesitas tocar `app.py`.
Ahí cambias el título, el emoji, la fuente, los colores del fondo, del encabezado, de las tarjetas,
de los botones y de los gráficos, las esquinas redondeadas y hasta el **modo oscuro**.

1. Abre `tema.py` y copia **todo** su contenido.
2. Entra a [chatgpt.com](https://chatgpt.com) y pega este mensaje (cambia la parte entre corchetes):

```text
Eres mi asistente de diseño. Te paso el archivo tema.py de mi dashboard hecho en Streamlit.
Quiero este estilo: [describe tu idea, ej.: "tema oscuro con verde neón, fuente Poppins,
título 'Mi análisis de ventas' con el emoji 🛒"].

Reglas:
- Cambia SOLO los valores que están a la derecha del "=". No borres ni renombres variables.
- Usa colores en formato hexadecimal ("#RRGGBB") y fuentes que existan en Google Fonts.
- La PALETA debe tener 8 colores que se distingan bien entre sí.
- Si usas MODO_OSCURO = True, el fondo y las tarjetas deben ser oscuros y el texto claro.
- Devuélveme el archivo tema.py COMPLETO en un solo bloque de código y, debajo,
  una lista corta de lo que cambiaste.

Este es mi tema.py:
[pega aquí el contenido de tema.py]
```

3. Copia la respuesta, reemplaza todo el contenido de `tema.py`, guarda con **Ctrl + S**
   y mira el dashboard: se actualiza solo (si no, recarga la página).
4. ¿Algo salió mal? Pégale a ChatGPT el mensaje de error rojo y pídele que lo corrija,
   o vuelve a copiar `tema.py` desde GitHub.

**Retos de diseño:** 🌙 un tema oscuro · 🏫 los colores de tu colegio o equipo favorito ·
♿ un tema de alto contraste fácil de leer · 🎨 una paleta de gráficos en tonos pastel.

---

## 🧭 Las 7 pestañas

| Pestaña | Para qué sirve |
|---|---|
| 📋 **Resumen** | Filas, columnas, % de nulos y el **tipo detectado** de cada columna (🔢 numérica, 🏷️ categórica, 📅 fecha, ✅ sí/no, 🆔 identificador, 📝 texto). |
| 🩺 **Diagnóstico** | Lista de problemas con la ruta para corregirlos, mapa de nulos, atípicos (IQR) y duplicados. |
| 🧹 **Limpieza** | ⚡ Limpieza automática o paso a paso: duplicados, nulos, textos, tipos, rangos, atípicos y nuevas columnas. Muestra el código, una vista previa y permite **deshacer**. |
| 🔎 **Explorar** | Tabla con búsqueda y orden, **tabla dinámica** (agrupar), conteo de valores y estadísticas. |
| 📊 **Dashboard** | KPIs configurables y gráficos que se adaptan a tus columnas: tiempo, categorías, distribución y correlación. |
| 🎨 **Constructor** | 10 tipos de gráfico. Eliges las columnas y ves el código Python del gráfico. |
| 💾 **Exportar** | **Reporte PDF del EDA**, CSV limpio, CSV filtrado, Excel con reporte de calidad y el script de limpieza. |

Los **filtros** de la barra lateral se crean solos según el tipo de cada columna y afectan las pestañas
Explorar, Dashboard y Constructor.

---

## 🎯 Ejercicio de la sesión

### Antes de empezar: consigue los datasets
Los archivos de práctica están en la carpeta `datasets/` del repositorio. Descárgalos a tu computador:
- **Desde GitHub:** abre el archivo → botón **Download raw file** (⬇️).
- **Desde Codespaces:** clic derecho sobre el archivo en el explorador → **Download…**

Luego, en la barra lateral del dashboard, usa **Archivo CSV, TXT o Excel → Browse files** para subirlo.

### Misión 0 · Calentamiento (10 min)
1. Sube el archivo **`ventas_tienda.csv`**.
2. En 📋 Resumen responde: ¿qué separador y codificación detectó la app? ¿Cuántas filas y columnas tiene?
3. Abre 🩺 Diagnóstico y anota los **3 problemas** que te parezcan más graves.

### Misión 1 · Detective de ventas (`ventas_tienda.csv`, 25 min)
Limpia **a mano** (sin el botón automático) y anota en tu cuaderno cada paso:

1. 🧱 Limpia los nombres de las columnas.
2. 🕳️ Convierte en nulos los textos que significan "sin dato".
3. 🔁 Convierte a número `precio_unitario` y `edad_cliente`, y a fecha la columna `fecha`.
4. 🔤 Unifica las variantes de `ciudad` y `metodo_de_pago`. ¿Quedó alguna ciudad repetida con otro nombre?
   Corrígela con **Reemplazar valores**.
5. 📏 Una edad de 999 no es real. Define un **rango válido** para la edad y decide: ¿eliminar la fila o convertir en nulo? ¿Por qué?
6. 📏 ¿Hay cantidades negativas o totales imposibles? Corrígelos.
7. 🕳️ Rellena los nulos que queden. ¿Usaste media, mediana o moda? Justifica.
8. 🧱 Elimina los duplicados.

**Preguntas** (respóndelas con 📊 Dashboard y 🔎 Explorar):
- ¿Qué ciudad vende más? ¿Qué mes fue el mejor?
- ¿Cuál es el método de pago más usado?
- Crea con 🎨 Constructor un gráfico que muestre algo interesante y escribe una conclusión.

### Misión 2 · Notas de estudiantes (`estudiantes_notas.csv`, 20 min)
Sube el archivo y prueba primero **⚡ Limpieza automática** y luego revisa el 📜 Historial.
- ¿Qué corrigió sola la app? ¿Qué **no** corrigió?
- La nota máxima es 5,0. ¿Hay notas imposibles?
- `genero` tiene `F`, `Femenino`, `M`, `Masculino`… unifícalo.
- 🔬 **Experimento:** en 📊 Dashboard mira la correlación entre `horas_estudio_semana` y `nota_final`.
  Después elimina las horas de estudio imposibles (¿alguien estudia 120 horas a la semana?) y vuelve a mirarla.
  ¿Qué le pasó a la correlación? ¿Qué nos enseña esto sobre los atípicos?

### Misión 3 · Sensores del clima (`sensores_clima.csv`, 15 min)
Este archivo viene separado por **tabulaciones**: observa que la app lo detecta sola.
- Hay temperaturas de 999 °C y −99 °C: son errores del sensor. Conviértelos en nulo.
- Para rellenar los nulos de una **serie de tiempo**, compara *mediana* contra *interpolar*. ¿Cuál tiene más sentido y por qué?
- Crea una columna con la **hora** y responde: ¿a qué hora hace más calor? ¿A qué hora hay más PM2.5? ¿Por qué crees que pasa?

### Misión 4 · Préstamos de la biblioteca (`prestamos_biblioteca.csv`, 15 min)
- `fecha_devolucion` tiene nulos. ¿Se deben rellenar? (Pista: ¿qué significa que un libro no tenga fecha de devolución?)
- Calcula los **días entre** `fecha_prestamo` y `fecha_devolucion`, y compáralos con `dias_prestamo`.
- `formato` tiene `Digital` y `E-book`: ¿son lo mismo?
- Agrupa `edad_usuario` en rangos y averigua qué género de libro prefiere cada rango.

### Misión 5 · Tu propio dataset (reto libre)
Descarga un CSV de [datos.gov.co](https://www.datos.gov.co) o [Kaggle](https://www.kaggle.com/datasets),
súbelo al dashboard y construye un análisis con **3 hallazgos** explicados.

---

## 📦 Entregable
1. El **reporte PDF del EDA** (💾 Exportar → 📑 Generar reporte PDF), con los gráficos y los pasos de limpieza.
2. El **script de limpieza** (`limpieza_*.py`) descargado desde 💾 Exportar.
3. Un párrafo con 3 hallazgos y las capturas de los gráficos del 🎨 Constructor que los respaldan.

---

## 🧠 Preguntas de reflexión
- ¿Cuándo conviene **eliminar** filas con nulos y cuándo **imputar** (rellenar)?
- ¿Por qué la **mediana** suele ser mejor que la **media** cuando hay atípicos?
- Un valor atípico, ¿siempre es un error? Da un ejemplo de un atípico real.
- ¿Por qué es importante tener el **script** de limpieza y no solo el archivo limpio?

---

## 💻 Retos de programación (nivel avanzado)
1. **Nueva estrategia de nulos:** en `utils/limpieza.py`, agrega "Rellenar con la mediana por grupo"
   (pista: `df.groupby("grupo")["col"].transform("median")`). Agrégala a `ESTRATEGIAS_NULOS`
   y a la función `op_nulos`.
2. **Nuevo gráfico:** en `utils/graficos.py`, agrega `"Sunburst"` a `TIPOS_GRAFICO` usando `px.sunburst`
   (es parecido al Treemap).
3. **Nuevo diagnóstico:** en `utils/diagnostico.py`, agrega un aviso cuando una columna tenga un solo valor
   (no aporta información a un modelo).

---

## 📚 Glosario rápido
- **Nulo (NaN):** celda sin dato.
- **Imputar:** rellenar un nulo con un valor estimado (media, mediana, moda…).
- **Moda:** el valor más frecuente.
- **Mediana:** el valor del centro al ordenar los datos; no le afectan los extremos.
- **Atípico (outlier):** valor muy alejado del resto.
- **IQR:** rango intercuartílico (Q3 − Q1). Es atípico lo que queda por fuera de Q1 − 1,5·IQR o de Q3 + 1,5·IQR.
- **Correlación:** qué tanto se mueven juntas dos variables (de −1 a 1).
