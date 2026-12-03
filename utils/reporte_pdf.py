"""
Genera un reporte PDF del análisis exploratorio (EDA).

Usa reportlab para el documento y matplotlib para los gráficos,
así no necesita navegador ni librerías extra para exportar imágenes.
"""
from __future__ import annotations

import io
import re
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from utils import diagnostico  # noqa: E402
from utils.carga import BOOLEANA, CATEGORICA, IDENTIFICADOR, VACIA, detectar_tipo  # noqa: E402
import tema  # noqa: E402
from utils.graficos import DIVERGENTE, PALETA  # noqa: E402

# ---------------------------------------------------------------- Fuentes
_FUENTES = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DejaVu", str(_FUENTES / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(_FUENTES / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DejaVuMono", str(_FUENTES / "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold")

# Colores tomados de tema.py
AZUL_OSCURO = colors.HexColor(tema.COLOR_TITULOS)
AZUL = colors.HexColor(tema.COLOR_PRINCIPAL)
GRIS = colors.HexColor(tema.COLOR_TEXTO_SECUNDARIO)
BORDE = colors.HexColor(tema.COLOR_BORDES)
FONDO = colors.HexColor("#f1f5f9")

E = {
    "titulo": ParagraphStyle("titulo", fontName="DejaVu-Bold", fontSize=22, leading=27, textColor=AZUL_OSCURO),
    "subtitulo": ParagraphStyle("subtitulo", fontName="DejaVu", fontSize=10.5, leading=15, textColor=GRIS),
    "h1": ParagraphStyle("h1", fontName="DejaVu-Bold", fontSize=14, leading=18, textColor=AZUL_OSCURO,
                         spaceBefore=14, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=11, leading=14, textColor=AZUL_OSCURO,
                         spaceBefore=8, spaceAfter=3),
    "texto": ParagraphStyle("texto", fontName="DejaVu", fontSize=9.5, leading=13.5, alignment=TA_LEFT),
    "nota": ParagraphStyle("nota", fontName="DejaVu", fontSize=8.5, leading=11.5, textColor=GRIS),
    "celda": ParagraphStyle("celda", fontName="DejaVu", fontSize=7.8, leading=9.8),
    "celda_b": ParagraphStyle("celda_b", fontName="DejaVu-Bold", fontSize=7.8, leading=9.8, textColor=colors.white),
    "codigo": ParagraphStyle("codigo", fontName="DejaVuMono", fontSize=7.3, leading=9.3, backColor=FONDO,
                             borderPadding=5, leftIndent=5, rightIndent=5, spaceBefore=3, spaceAfter=8),
}
ANCHO = A4[0] - 3.6 * cm

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.5, "axes.titlesize": 10, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#c8c8c8", "axes.grid": True, "grid.color": "#ececec", "axes.axisbelow": True,
    "axes.prop_cycle": matplotlib.cycler(color=PALETA),
})


# ---------------------------------------------------------------- Utilidades
def fmt(valor, decimales: int = 0) -> str:
    try:
        if valor is None or (isinstance(valor, float) and np.isnan(valor)):
            return "—"
        texto = f"{float(valor):,.{decimales}f}"
    except (TypeError, ValueError):
        return str(valor)
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def limpiar(texto: str) -> str:
    """Escapa caracteres especiales y convierte el markdown simple a etiquetas de reportlab."""
    texto = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️]", "", str(texto))
    texto = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    texto = re.sub(r"\*(.+?)\*", r"<i>\1</i>", texto)
    texto = re.sub(r"`(.+?)`", r'<font face="DejaVuMono">\1</font>', texto)
    return texto.strip()


def tabla(df: pd.DataFrame, anchos: list[float] | None = None, max_filas: int = 40) -> Table:
    datos = [[Paragraph(limpiar(c), E["celda_b"]) for c in df.columns]]
    for _, fila in df.head(max_filas).iterrows():
        celdas = []
        for v in fila:
            if isinstance(v, (float, np.floating)):
                v = fmt(v, 2) if v % 1 else fmt(v)
            elif isinstance(v, (int, np.integer)):
                v = fmt(v)
            celdas.append(Paragraph(limpiar(v), E["celda"]))
        datos.append(celdas)
    if anchos is None:
        anchos = [ANCHO / len(df.columns)] * len(df.columns)
    t = Table(datos, colWidths=anchos, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FONDO]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, BORDE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def imagen(fig, ancho: float = ANCHO) -> Image:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buffer.seek(0)
    img = Image(buffer)
    proporcion = img.imageHeight / img.imageWidth
    img.drawWidth, img.drawHeight = ancho, ancho * proporcion
    return img


def corto(texto: str, n: int = 22) -> str:
    texto = str(texto)
    return texto if len(texto) <= n else texto[: n - 1] + "…"


# ---------------------------------------------------------------- Gráficos
def grafico_nulos(original: pd.DataFrame, df: pd.DataFrame):
    antes = original.isna().mean() * 100
    despues = (df.isna().mean() * 100).reindex(antes.index)
    cols = antes[(antes > 0) | (despues.fillna(0) > 0)].sort_values().index
    if len(cols) == 0:
        return None
    fig, ax = plt.subplots(figsize=(7.5, max(1.8, 0.32 * len(cols) + 0.8)))
    y = np.arange(len(cols))
    ax.barh(y + 0.2, antes[cols], height=0.38, color="#c8d6ea", label="Archivo original")
    ax.barh(y - 0.2, despues[cols].fillna(0), height=0.38, color=PALETA[0], label="Después de limpiar")
    ax.set_yticks(y, [corto(c, 28) for c in cols])
    ax.set_xlabel("% de nulos")
    ax.set_title("Porcentaje de valores nulos por columna")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="y", visible=False)
    return fig


def grafico_histogramas(df: pd.DataFrame, columnas: list[str]):
    n = len(columnas)
    filas = int(np.ceil(n / 3))
    fig, ejes = plt.subplots(filas, 3, figsize=(7.5, 2.1 * filas))
    ejes = np.atleast_1d(ejes).ravel()
    for ax, col in zip(ejes, columnas):
        datos = df[col].dropna()
        ax.hist(datos, bins=min(30, max(5, datos.nunique())), color=PALETA[0], edgecolor="white", linewidth=0.6)
        ax.axvline(datos.median(), color=PALETA[1], linewidth=1.4, label="mediana")
        ax.set_title(corto(col, 26), fontsize=8.5)
        ax.tick_params(labelsize=7)
        ax.grid(axis="x", visible=False)
    for ax in ejes[n:]:
        ax.set_visible(False)
    ejes[0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    return fig


def grafico_categorias(df: pd.DataFrame, columnas: list[str]):
    n = len(columnas)
    filas = int(np.ceil(n / 2))
    fig, ejes = plt.subplots(filas, 2, figsize=(7.5, 2.5 * filas))
    ejes = np.atleast_1d(ejes).ravel()
    for ax, col in zip(ejes, columnas):
        conteo = df[col].astype("string").value_counts().head(8).sort_values()
        ax.barh([corto(v, 20) for v in conteo.index], conteo.values, color=PALETA[0], height=0.7)
        for i, v in enumerate(conteo.values):
            ax.text(v, i, f" {fmt(v)}", va="center", fontsize=7, color="#333333")
        ax.set_title(corto(col, 30), fontsize=8.5)
        ax.tick_params(labelsize=7)
        ax.grid(axis="y", visible=False)
        ax.margins(x=0.15)
    for ax in ejes[n:]:
        ax.set_visible(False)
    fig.tight_layout()
    return fig


def grafico_correlacion(df: pd.DataFrame, columnas: list[str]):
    corr = df[columnas].corr(numeric_only=True)
    n = len(corr)
    fig, ax = plt.subplots(figsize=(min(7.5, 1.0 + 0.75 * n), min(6.5, 0.8 + 0.65 * n)))
    mapa = matplotlib.colors.LinearSegmentedColormap.from_list(
        "div", DIVERGENTE)
    im = ax.imshow(corr.values, cmap=mapa, vmin=-1, vmax=1)
    etiquetas = [corto(c, 16) for c in corr.columns]
    ax.set_xticks(range(n), etiquetas, rotation=40, ha="right", fontsize=7)
    ax.set_yticks(range(n), etiquetas, fontsize=7)
    ax.grid(False)
    for i in range(n):
        for j in range(n):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=6.5, color="#191919")
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Correlación entre variables numéricas")
    return fig


def grafico_tiempo(df: pd.DataFrame, col: str):
    fechas = df[col].dropna()
    dias = (fechas.max() - fechas.min()).days
    freq, nombre = ("h", "hora") if dias <= 3 else ("D", "día") if dias <= 62 else ("W", "semana") if dias <= 400 else ("M", "mes")
    serie = fechas.dt.to_period(freq).dt.to_timestamp().value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(7.5, 2.4))
    ax.plot(serie.index, serie.values, color=PALETA[0], linewidth=1.8, marker="o" if len(serie) <= 30 else None,
            markersize=4)
    ax.set_title(f"Registros por {nombre} según {corto(col, 30)}")
    ax.set_ylabel("registros")
    ax.grid(axis="x", visible=False)
    fig.autofmt_xdate()
    return fig


# ---------------------------------------------------------------- Reporte
def generar_pdf(
    original: pd.DataFrame,
    df: pd.DataFrame,
    historial: list,
    nombre_archivo: str,
    descripcion_lectura: str = "",
    incluir_graficos: bool = True,
    incluir_codigo: bool = True,
    nota_filtros: str = "",
) -> bytes:
    buffer = io.BytesIO()
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

    def pie_pagina(canvas, doc):
        canvas.saveState()
        canvas.setFont("DejaVu", 7.5)
        canvas.setFillColor(GRIS)
        canvas.drawString(1.8 * cm, 1.1 * cm, f"Reporte EDA · {nombre_archivo}")
        canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"Página {doc.page}")
        canvas.setStrokeColor(BORDE)
        canvas.line(1.8 * cm, 1.45 * cm, A4[0] - 1.8 * cm, 1.45 * cm)
        canvas.restoreState()

    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.6 * cm, bottomMargin=2 * cm,
                            title=f"Reporte EDA - {nombre_archivo}", author=tema.TITULO)
    h: list = []
    contador = iter(range(1, 20))

    def seccion(nombre: str) -> Paragraph:
        return Paragraph(f"{next(contador)}. {nombre}", E["h1"])

    # Portada
    h.append(Paragraph("Reporte de análisis exploratorio de datos", E["titulo"]))
    h.append(Spacer(1, 4))
    h.append(Paragraph(limpiar(f"Archivo: **{nombre_archivo}** · Generado el {fecha}"), E["subtitulo"]))
    if descripcion_lectura:
        h.append(Paragraph(limpiar(descripcion_lectura), E["subtitulo"]))
    if nota_filtros:
        h.append(Paragraph(limpiar(nota_filtros), E["subtitulo"]))
    h.append(Spacer(1, 10))

    # 1. Resumen
    h.append(seccion("Resumen general"))
    celdas_o, celdas_d = max(original.size, 1), max(df.size, 1)
    resumen = pd.DataFrame({
        "Indicador": ["Filas", "Columnas", "Celdas nulas", "% de celdas nulas", "Filas duplicadas"],
        "Archivo original": [fmt(len(original)), fmt(original.shape[1]), fmt(original.isna().sum().sum()),
                             f"{fmt(original.isna().sum().sum() / celdas_o * 100, 1)} %", fmt(original.duplicated().sum())],
        "Datos analizados": [fmt(len(df)), fmt(df.shape[1]), fmt(df.isna().sum().sum()),
                             f"{fmt(df.isna().sum().sum() / celdas_d * 100, 1)} %", fmt(df.duplicated().sum())],
    })
    h.append(tabla(resumen, [ANCHO * 0.4, ANCHO * 0.3, ANCHO * 0.3]))
    h.append(Spacer(1, 4))
    h.append(Paragraph(limpiar(f"Se aplicaron **{len(historial)}** pasos de limpieza (ver sección final)."), E["nota"]))

    # 2. Columnas
    h.append(seccion("Columnas y tipos de dato"))
    perfil = pd.DataFrame([{
        "Columna": c,
        "Tipo detectado": detectar_tipo(df[c]),
        "Tipo pandas": str(df[c].dtype),
        "Nulos": int(df[c].isna().sum()),
        "% nulos": f"{fmt(df[c].isna().mean() * 100, 1)} %",
        "Únicos": int(df[c].nunique()),
        "Ejemplo": corto(df[c].dropna().iloc[0], 24) if df[c].notna().any() else "",
    } for c in df.columns])
    h.append(tabla(perfil, [ANCHO * w for w in (0.22, 0.15, 0.12, 0.09, 0.1, 0.09, 0.23)], max_filas=80))

    # 3. Hallazgos
    h.append(seccion("Hallazgos de calidad"))
    etiquetas = {"error": ("Importante", "#ec4647"), "aviso": ("Revisar", "#d28e05"), "info": ("Nota", "#257de0")}
    for nivel, texto in diagnostico.sugerencias(df):
        nombre, color = etiquetas[nivel]
        texto = re.sub(r"\s*→.*$", "", texto)  # quita la ruta de la interfaz
        h.append(Paragraph(f'<font color="{color}"><b>{nombre}:</b></font> {limpiar(texto)}', E["texto"]))
        h.append(Spacer(1, 2))

    if incluir_graficos:
        fig = grafico_nulos(original, df)
        if fig is not None:
            h.append(Spacer(1, 6))
            h.append(imagen(fig))

    # 4. Estadísticas numéricas
    numericas = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])
                 and detectar_tipo(df[c]) not in (IDENTIFICADOR, VACIA)]
    if numericas:
        h.append(seccion("Variables numéricas"))
        est = diagnostico.resumen_numerico(df[numericas]).rename(columns={
            "registros": "n", "desv. estándar": "desv.", "mínimo": "mín.", "Q1 (25 %)": "Q1",
            "Q3 (75 %)": "Q3", "máximo": "máx."})
        h.append(tabla(est, [ANCHO * 0.19] + [ANCHO * 0.09] * 9, max_filas=60))
        if incluir_graficos:
            h.append(KeepTogether([
                Paragraph("Distribución de cada variable", E["h2"]),
                Paragraph("La línea naranja marca la mediana.", E["nota"]),
                imagen(grafico_histogramas(df, numericas[:9])),
            ]))

        atip = diagnostico.resumen_atipicos(df[numericas])
        if not atip.empty:
            h.append(KeepTogether([
                Paragraph("Valores atípicos (método IQR)", E["h2"]),
                Paragraph("Un valor es atípico si queda por fuera de [Q1 − 1,5·IQR, Q3 + 1,5·IQR]. "
                          "No siempre es un error: hay que revisarlo con criterio.", E["nota"]),
                Spacer(1, 3),
                tabla(atip, [ANCHO * 0.22] + [ANCHO * 0.13] * 6),
            ]))

        if incluir_graficos and len(numericas) >= 2:
            h.append(KeepTogether([
                Paragraph("Relación entre variables", E["h2"]),
                Paragraph("Cerca de 1: suben juntas · cerca de −1: una sube y la otra baja · cerca de 0: sin relación lineal.",
                          E["nota"]),
                imagen(grafico_correlacion(df, numericas[:12]), ancho=min(ANCHO, 15 * cm)),
            ]))

    # 5. Categóricas
    categoricas = [c for c in df.columns if detectar_tipo(df[c]) in (CATEGORICA, BOOLEANA)]
    if categoricas:
        h.append(seccion("Variables categóricas"))
        h.append(tabla(diagnostico.resumen_categoricas(df).rename(columns=str.capitalize),
                       [ANCHO * 0.35, ANCHO * 0.2, ANCHO * 0.3, ANCHO * 0.15]))
        if incluir_graficos:
            h.append(KeepTogether([
                Paragraph("Valores más frecuentes", E["h2"]),
                imagen(grafico_categorias(df, categoricas[:6])),
            ]))

    # 6. Tiempo
    fechas = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c]) and df[c].notna().any()]
    if fechas and incluir_graficos:
        h.append(KeepTogether([
            seccion("Evolución en el tiempo"),
            Paragraph(limpiar(f"Rango de **{fechas[0]}**: {df[fechas[0]].min():%d/%m/%Y} a {df[fechas[0]].max():%d/%m/%Y}."),
                      E["texto"]),
            imagen(grafico_tiempo(df, fechas[0])),
        ]))

    # 7. Limpieza
    h.append(PageBreak())
    h.append(seccion("Pasos de limpieza aplicados"))
    if not historial:
        h.append(Paragraph("No se aplicaron pasos de limpieza: el análisis corresponde al archivo original.", E["texto"]))
    for i, paso in enumerate(historial, 1):
        bloque = [Paragraph(limpiar(f"**{i}. {paso.titulo}**"), E["texto"]),
                  Paragraph(limpiar(f"Efecto: {paso.resumen()}"), E["nota"])]
        if incluir_codigo:
            bloque.append(Preformatted(paso.codigo, E["codigo"], maxLineLength=100))
        else:
            bloque.append(Spacer(1, 5))
        h.append(KeepTogether(bloque))

    doc.build(h, onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    return buffer.getvalue()
