"""Estilo de los gráficos y constructor de gráficos que genera código Plotly."""
from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import tema

# Los colores se editan en tema.py
PALETA = list(tema.PALETA)
SECUENCIAL = list(tema.SECUENCIAL)
DIVERGENTE = list(tema.DIVERGENTE)

px.defaults.template = "plotly_dark" if tema.MODO_OSCURO else "plotly_white"
px.defaults.color_discrete_sequence = PALETA
px.defaults.color_continuous_scale = SECUENCIAL

AGREGACIONES = {
    "Suma": "sum",
    "Promedio": "mean",
    "Mediana": "median",
    "Mínimo": "min",
    "Máximo": "max",
}
CONTEO = "(contar registros)"
FRECUENCIAS = {
    "Sin agrupar": None,
    "Hora": "h",
    "Día": "D",
    "Semana": "W",
    "Mes": "M",
    "Trimestre": "Q",
    "Año": "Y",
}
TIPOS_GRAFICO = [
    "Barras",
    "Líneas",
    "Área",
    "Dispersión",
    "Histograma",
    "Caja (boxplot)",
    "Violín",
    "Torta / Dona",
    "Mapa de calor",
    "Treemap",
]


def estilo(fig: go.Figure, alto: int = 420) -> go.Figure:
    fig.update_layout(
        height=alto,
        font=dict(family=f"{tema.FUENTE}, sans-serif", size=tema.TAMANO_TEXTO_GRAFICOS, color=tema.COLOR_TEXTO),
        title=dict(font=dict(size=tema.TAMANO_TEXTO_GRAFICOS + 3, color=tema.COLOR_TITULOS), x=0, xanchor="left"),
        margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(title=None, bgcolor="rgba(0,0,0,0)"),
        colorway=PALETA,
        hoverlabel=dict(bgcolor=tema.COLOR_TARJETAS, font_size=13, font_color=tema.COLOR_TEXTO),
        barcornerradius=4,
        bargap=0.18,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(showgrid=False, linecolor=tema.COLOR_BORDES, title_font=dict(color=tema.COLOR_TEXTO_SECUNDARIO))
    fig.update_yaxes(gridcolor=tema.COLOR_BORDES, zeroline=False, title_font=dict(color=tema.COLOR_TEXTO_SECUNDARIO))
    fig.update_traces(selector=dict(type="scatter", mode="lines+markers"), line=dict(width=2), marker=dict(size=8))
    fig.update_traces(selector=dict(type="scatter", mode="lines"), line=dict(width=2))
    return fig


def q(nombre: str | None) -> str:
    return json.dumps(nombre, ensure_ascii=False) if nombre is not None else "None"


def codigo_grafico(
    df: pd.DataFrame,
    tipo: str,
    x: str | None = None,
    y: str | None = None,
    color: str | None = None,
    agregacion: str = "Suma",
    frecuencia: str = "Sin agrupar",
    top_n: int | None = None,
    horizontal: bool = False,
    nbins: int = 30,
    titulo: str = "",
) -> str:
    """Devuelve el código Python (pandas + plotly) que dibuja el gráfico pedido."""
    lineas: list[str] = []
    agg = AGREGACIONES.get(agregacion, "sum")
    t = f", title={q(titulo)}" if titulo else ""

    def agrupar(claves: list[str], valor: str | None) -> str:
        lista = ", ".join(q(k) for k in claves)
        if valor is None or valor == CONTEO:
            lineas.append(f"datos = df.groupby([{lista}], as_index=False).size().rename(columns={{'size': 'registros'}})")
            return "registros"
        lineas.append(f"datos = df.groupby([{lista}], as_index=False)[{q(valor)}].agg({q(agg)})")
        return valor

    if tipo in ("Barras", "Líneas", "Área"):
        if not x:
            raise ValueError("Elige la columna del eje X.")
        claves = [x] + ([color] if color and color != x else [])
        es_fecha = pd.api.types.is_datetime64_any_dtype(df[x])
        freq = FRECUENCIAS.get(frecuencia)
        if es_fecha and freq:
            lineas.append("df = df.copy()")
            lineas.append(f"df[{q(x)}] = df[{q(x)}].dt.to_period({q(freq)}).dt.to_timestamp()")
        yy = agrupar(claves, y)
        if top_n and not es_fecha and not pd.api.types.is_numeric_dtype(df[x]):
            lineas.append(f"top = datos.groupby({q(x)})[{q(yy)}].sum().nlargest({top_n}).index")
            lineas.append(f"datos = datos[datos[{q(x)}].isin(top)]")
        if tipo == "Barras":
            orden = "ascending=True" if horizontal else "ascending=False"
            if es_fecha or pd.api.types.is_numeric_dtype(df[x]):
                lineas.append(f"datos = datos.sort_values({q(x)})")
            else:
                lineas.append(f"datos = datos.sort_values({q(yy)}, {orden})")
            c = f", color={q(color)}, barmode='group'" if color and color != x else ""
            if horizontal:
                lineas.append(f"fig = px.bar(datos, x={q(yy)}, y={q(x)}, orientation='h'{c}{t})")
            else:
                lineas.append(f"fig = px.bar(datos, x={q(x)}, y={q(yy)}{c}{t})")
        else:
            lineas.append(f"datos = datos.sort_values({q(x)})")
            c = f", color={q(color)}" if color and color != x else ""
            funcion = "px.line" if tipo == "Líneas" else "px.area"
            pocos_puntos = (not es_fecha) or freq in ("W", "M", "Q", "Y")
            extra = ", markers=True" if tipo == "Líneas" and pocos_puntos else ""
            lineas.append(f"fig = {funcion}(datos, x={q(x)}, y={q(yy)}{c}{extra}{t})")

    elif tipo == "Dispersión":
        if not x or not y or y == CONTEO:
            raise ValueError("La dispersión necesita dos columnas numéricas (X e Y).")
        c = f", color={q(color)}" if color else ""
        lineas.append(f"fig = px.scatter(df, x={q(x)}, y={q(y)}{c}, opacity=0.7{t})")

    elif tipo == "Histograma":
        if not x:
            raise ValueError("Elige la columna numérica.")
        c = f", color={q(color)}, barmode='overlay'" if color else ""
        lineas.append(f"fig = px.histogram(df, x={q(x)}, nbins={nbins}{c}{t})")

    elif tipo in ("Caja (boxplot)", "Violín"):
        if not y or y == CONTEO:
            raise ValueError("Elige la columna numérica (eje Y).")
        xx = f", x={q(x)}" if x else ""
        c = f", color={q(color)}" if color else ""
        if tipo == "Violín":
            lineas.append(f"fig = px.violin(df{xx}, y={q(y)}{c}, box=True{t})")
        else:
            lineas.append(f"fig = px.box(df{xx}, y={q(y)}{c}, points='outliers'{t})")

    elif tipo == "Torta / Dona":
        if not x:
            raise ValueError("Elige la columna de categorías.")
        yy = agrupar([x], y)
        lineas.append(f"datos = datos.sort_values({q(yy)}, ascending=False)")
        if top_n:
            lineas.append("# Las categorías pequeñas se agrupan en 'Otros'")
            lineas.append(f"datos[{q(x)}] = datos[{q(x)}].astype(str)")
            lineas.append(f"datos.loc[datos.index[{top_n}:], {q(x)}] = 'Otros'")
            lineas.append(f"datos = datos.groupby({q(x)}, as_index=False)[{q(yy)}].sum()")
        lineas.append(f"fig = px.pie(datos, names={q(x)}, values={q(yy)}, hole=0.5{t})")

    elif tipo == "Mapa de calor":
        if not x or not color:
            raise ValueError("El mapa de calor necesita dos columnas de categorías: X y Filas.")
        if y is None or y == CONTEO:
            lineas.append(f"tabla = pd.crosstab(df[{q(color)}], df[{q(x)}])")
        else:
            lineas.append(f"tabla = df.pivot_table(index={q(color)}, columns={q(x)}, values={q(y)}, aggfunc={q(agg)})")
        lineas.append(f"fig = px.imshow(tabla, text_auto='.3s', aspect='auto'{t})")

    elif tipo == "Treemap":
        if not x:
            raise ValueError("Elige al menos una columna de categorías.")
        ruta = [x] + ([color] if color and color != x else [])
        yy = agrupar(ruta, y)
        lista = ", ".join(q(k) for k in ruta)
        lineas.append(f"fig = px.treemap(datos, path=[{lista}], values={q(yy)}{t})")
    else:
        raise ValueError(f"Tipo de gráfico desconocido: {tipo}")

    return "\n".join(lineas)


def ejecutar_grafico(df: pd.DataFrame, codigo: str) -> go.Figure:
    entorno = {"pd": pd, "px": px, "df": df}
    exec(codigo, entorno)  # noqa: S102 - código generado por la propia app
    return entorno["fig"]
