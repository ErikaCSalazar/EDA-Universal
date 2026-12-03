"""
🎨 TEMA VISUAL DEL DASHBOARD
============================
Este es el ÚNICO archivo que necesitas editar para cambiar cómo se ve la app.

Reglas:
  1. Cambia solo lo que está a la DERECHA del signo "=".
  2. Los colores van entre comillas y en formato hexadecimal: "#1d4ed8".
     Busca colores en: https://htmlcolorcodes.com/es/
  3. No borres ningún nombre de la izquierda (la app los necesita).
  4. Guarda el archivo (Ctrl + S) y recarga la página del dashboard.

Si algo se daña, vuelve a copiar este archivo desde GitHub.
"""

# ---------------------------------------------------------------------------
# 1. TEXTOS DE LA APP
# ---------------------------------------------------------------------------
TITULO = "Mi análisis de ventas"
ICONO = "🛒"  # emoji que aparece en el título y en la pestaña del navegador
SUBTITULO = (
    "Carga un archivo, diagnostica su calidad, límpialo paso a paso viendo el código "
    "pandas de cada acción y explóralo con filtros, tablas dinámicas y gráficos interactivos."
)
PIE_DE_PAGINA = "Mi análisis de ventas · Streamlit + pandas + Plotly"

# ---------------------------------------------------------------------------
# 2. TIPOGRAFÍA
# ---------------------------------------------------------------------------
# Nombre de una fuente de Google Fonts (https://fonts.google.com), por ejemplo:
# "Inter", "Poppins", "Roboto", "Montserrat", "Nunito", "Lato"
FUENTE = "Poppins"
TAMANO_TEXTO_GRAFICOS = 13  # tamaño de letra dentro de los gráficos

# ---------------------------------------------------------------------------
# 3. COLORES GENERALES
# ---------------------------------------------------------------------------
# ¿Tema oscuro? Pon True y cambia también los colores de abajo a tonos oscuros
# (fondo y tarjetas oscuros, texto y títulos claros).
MODO_OSCURO = True

COLOR_FONDO = "#101A1B"           # fondo de toda la página
COLOR_TARJETAS = "#1A2929"        # fondo de métricas, gráficos y barra lateral
COLOR_BORDES = "#294441"          # líneas alrededor de las tarjetas
COLOR_TEXTO = "#E2F3EF"           # texto normal de toda la app
COLOR_TITULOS = "#F0FFFA"         # títulos de cada sección
COLOR_TEXTO_SECUNDARIO = "#91B8AE"  # descripciones y textos pequeños
COLOR_PRINCIPAL = "#10B981"       # botones, pestaña activa y detalles

# ---------------------------------------------------------------------------
# 4. ENCABEZADO (el banner grande de arriba)
# ---------------------------------------------------------------------------
# Es un degradado de 3 colores: inicio → centro → final
ENCABEZADO_COLOR_1 = "#064E3B"
ENCABEZADO_COLOR_2 = "#047F72"
ENCABEZADO_COLOR_3 = "#0D9488"
ENCABEZADO_COLOR_TEXTO = "#FFFFFF"

# ---------------------------------------------------------------------------
# 5. FORMA
# ---------------------------------------------------------------------------
REDONDEO = 18  # qué tan redondeadas son las esquinas (0 = cuadradas, 30 = muy redondas)
SOMBRAS = True  # True = tarjetas con sombra · False = diseño plano

# ---------------------------------------------------------------------------
# 6. COLORES DE LOS GRÁFICOS
# ---------------------------------------------------------------------------
# Colores para las categorías, en orden (1.ª categoría, 2.ª, 3.ª…).
# Deja al menos 8 colores y procura que se distingan bien entre sí.
PALETA = [
    "#10B981",  # Verde esmeralda
    "#22D3EE",  # Turquesa
    "#F59E0B",  # Ámbar
    "#A78BFA",  # Violeta
    "#F472B6",  # Rosa
    "#60A5FA",  # Azul
    "#FB7185",  # Coral
    "#D4D4D8"   # Gris claro
]

# Escala para valores de menor a mayor (del más claro al más oscuro)
SECUENCIAL = ["#D1FAE5", "#A7F3D0", "#6EE7B7", "#34D399", "#10B981", "#047857", "#064E3B"]

# Escala para correlaciones: negativo → cero → positivo
DIVERGENTE = ["#F87171", "#FCA5A5", "#374151", "#5EEAD4", "#0F766E"]
