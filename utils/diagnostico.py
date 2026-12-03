"""Diagnóstico de calidad de datos: nulos, duplicados, atípicos y sugerencias."""
from __future__ import annotations

import pandas as pd

from utils.carga import (
    CATEGORICA,
    FECHA,
    NUMERICA,
    VACIA,
    detectar_tipo,
    es_texto,
    sugerencia_tipo,
)


def _n(valor: float) -> str:
    """Número en formato colombiano con máximo 2 decimales: 1.250,5"""
    texto = f"{valor:,.2f}".rstrip("0").rstrip(".")
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def resumen_nulos(df: pd.DataFrame) -> pd.DataFrame:
    tabla = pd.DataFrame(
        {
            "columna": df.columns,
            "nulos": df.isna().sum().values,
            "% nulos": (df.isna().mean() * 100).round(1).values,
        }
    )
    return tabla.sort_values("nulos", ascending=False).reset_index(drop=True)


def resumen_atipicos(df: pd.DataFrame, factor: float = 1.5) -> pd.DataFrame:
    filas = []
    for col in df.select_dtypes(include="number").columns:
        serie = df[col].dropna()
        if serie.nunique() < 3:
            continue
        q1, q3 = serie.quantile([0.25, 0.75])
        iqr = q3 - q1
        inf, sup = q1 - factor * iqr, q3 + factor * iqr
        n = int(((serie < inf) | (serie > sup)).sum())
        filas.append(
            {
                "columna": col,
                "atípicos": n,
                "% atípicos": round(n / len(serie) * 100, 1) if len(serie) else 0,
                "límite inferior": round(float(inf), 2),
                "límite superior": round(float(sup), 2),
                "mínimo": round(float(serie.min()), 2),
                "máximo": round(float(serie.max()), 2),
            }
        )
    return pd.DataFrame(filas)


def variantes_texto(serie: pd.Series) -> int:
    """Cuántos valores distintos 'sobran' por diferencias de mayúsculas, tildes o espacios."""
    texto = serie.dropna().astype("string").str.strip()
    if texto.empty:
        return 0
    clave = (
        texto.str.lower().str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii")
    )
    return int(serie.dropna().nunique() - clave.nunique())


def sugerencias(df: pd.DataFrame) -> list[tuple[str, str]]:
    """Lista de (nivel, mensaje). nivel: 'error' | 'aviso' | 'info'."""
    msgs: list[tuple[str, str]] = []
    dup = int(df.duplicated().sum())
    if dup:
        msgs.append(("error", f"Hay **{dup}** filas duplicadas → *Limpieza › Filas y columnas › Eliminar duplicados*."))

    for col in df.columns:
        serie = df[col]
        tipo = detectar_tipo(serie)
        pct = serie.isna().mean() * 100
        if tipo == VACIA:
            msgs.append(("error", f"**{col}** está completamente vacía → elimínala."))
            continue
        if pct > 60:
            msgs.append(("error", f"**{col}** tiene {pct:.0f} % de nulos → considera eliminar la columna."))
        elif pct > 0:
            msgs.append(("aviso", f"**{col}** tiene {pct:.1f} % de nulos → *Limpieza › Nulos*."))

        sugerido = sugerencia_tipo(serie)
        if sugerido == NUMERICA:
            msgs.append(("aviso", f"**{col}** está guardada como texto pero son números (ej. `{serie.dropna().iloc[0]}`) → *Limpieza › Tipos › Número*."))
        elif sugerido == FECHA:
            msgs.append(("aviso", f"**{col}** son fechas guardadas como texto → *Limpieza › Tipos › Fecha*."))

        if es_texto(serie) and tipo == CATEGORICA:
            extra = variantes_texto(serie)
            if extra:
                msgs.append(("aviso", f"**{col}** tiene {extra} variantes de escritura del mismo valor (mayúsculas, tildes, espacios) → *Limpieza › Texto › Unificar variantes*."))

    atip = resumen_atipicos(df)
    for _, fila in atip[atip["atípicos"] > 0].iterrows() if not atip.empty else []:
        msgs.append(("info", f"**{fila['columna']}** tiene {fila['atípicos']} valores atípicos (rango normal ≈ {_n(fila['límite inferior'])} a {_n(fila['límite superior'])}; máximo {_n(fila['máximo'])}) → revísalos en *Limpieza › Valores atípicos*."))

    if not msgs:
        msgs.append(("info", "No se detectaron problemas evidentes. ¡Datos en buen estado!"))
    return msgs


def resumen_categoricas(df: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for col in df.columns:
        if detectar_tipo(df[col]) != CATEGORICA:
            continue
        conteo = df[col].value_counts()
        filas.append(
            {
                "columna": col,
                "valores únicos": int(df[col].nunique()),
                "más frecuente": str(conteo.index[0]) if not conteo.empty else "",
                "frecuencia": int(conteo.iloc[0]) if not conteo.empty else 0,
            }
        )
    return pd.DataFrame(filas)


def resumen_numerico(df: pd.DataFrame) -> pd.DataFrame:
    num = df.select_dtypes(include="number")
    if num.empty:
        return pd.DataFrame()
    tabla = num.describe().T.reset_index()
    return tabla.rename(
        columns={
            "index": "columna", "count": "registros", "mean": "media", "std": "desv. estándar",
            "min": "mínimo", "25%": "Q1 (25 %)", "50%": "mediana", "75%": "Q3 (75 %)", "max": "máximo",
        }
    ).round(2)
