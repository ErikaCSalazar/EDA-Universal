"""
Carga de archivos y detección automática de tipos de columna.

Funciona con cualquier CSV: detecta solo el separador (, ; tabulación |)
y la codificación (UTF-8 o latin-1, la que usa Excel en español).
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass

import pandas as pd

SEPARADORES = {
    "Automático": None,
    "Coma ( , )": ",",
    "Punto y coma ( ; )": ";",
    "Tabulación": "\t",
    "Barra vertical ( | )": "|",
}
CODIFICACIONES = ["Automática", "utf-8", "latin-1"]

NOMBRES_SEPARADOR = {",": "coma", ";": "punto y coma", "\t": "tabulación", "|": "barra vertical"}


@dataclass
class InfoLectura:
    """Cómo se leyó el archivo (sirve para generar el código pandas)."""

    nombre: str
    separador: str | None
    codificacion: str | None
    es_excel: bool = False

    def codigo(self) -> str:
        if self.es_excel:
            return f'df = pd.read_excel("{self.nombre}")'
        partes = [f'"{self.nombre}"']
        if self.separador and self.separador != ",":
            partes.append(f"sep={self.separador!r}")
        if self.codificacion and self.codificacion not in ("utf-8", "utf-8-sig"):
            partes.append(f"encoding={self.codificacion!r}")
        return f"df = pd.read_csv({', '.join(partes)})"


def _decodificar(contenido: bytes, codificacion: str | None) -> tuple[str, str]:
    if codificacion:
        return contenido.decode(codificacion, errors="replace"), codificacion
    for cod in ("utf-8-sig", "utf-8"):
        try:
            return contenido.decode(cod), cod
        except UnicodeDecodeError:
            continue
    return contenido.decode("latin-1"), "latin-1"


def _detectar_separador(texto: str) -> str:
    muestra = "\n".join(texto.splitlines()[:50])
    try:
        return csv.Sniffer().sniff(muestra, delimiters=",;\t|").delimiter
    except csv.Error:
        primera = texto.splitlines()[0] if texto else ""
        conteos = {sep: primera.count(sep) for sep in (",", ";", "\t", "|")}
        return max(conteos, key=conteos.get)


def leer_archivo(
    contenido: bytes,
    nombre: str,
    separador: str | None = None,
    codificacion: str | None = None,
) -> tuple[pd.DataFrame, InfoLectura]:
    """Lee un CSV (o Excel) desde bytes y devuelve el DataFrame y cómo se leyó."""
    if nombre.lower().endswith((".xlsx", ".xls")):
        df = pd.read_excel(io.BytesIO(contenido))
        return df, InfoLectura(nombre, None, None, es_excel=True)

    texto, cod = _decodificar(contenido, codificacion)
    sep = separador or _detectar_separador(texto)
    df = pd.read_csv(io.StringIO(texto), sep=sep)
    df.columns = [str(c) for c in df.columns]
    return df, InfoLectura(nombre, sep, "latin-1" if cod == "latin-1" else "utf-8")


# --------------------------------------------------------------------------
# Detección de tipos
# --------------------------------------------------------------------------
NUMERICA = "Numérica"
CATEGORICA = "Categórica"
FECHA = "Fecha"
BOOLEANA = "Booleana"
IDENTIFICADOR = "Identificador"
TEXTO = "Texto libre"
VACIA = "Vacía"

ICONOS = {
    NUMERICA: "🔢",
    CATEGORICA: "🏷️",
    FECHA: "📅",
    BOOLEANA: "✅",
    IDENTIFICADOR: "🆔",
    TEXTO: "📝",
    VACIA: "⬜",
}


def es_texto(serie: pd.Series) -> bool:
    return pd.api.types.is_object_dtype(serie) or pd.api.types.is_string_dtype(serie)


def proporcion_numerica(serie: pd.Series) -> float:
    """Qué fracción de los valores no nulos se puede convertir a número
    (quitando símbolos como $, % y separadores de miles)."""
    valores = serie.dropna().astype(str).str.strip()
    valores = valores[valores != ""]
    if valores.empty:
        return 0.0
    # Solo dígitos, separadores, signo, moneda y porcentaje: "$ 28.000", "71%", "3,5"
    patron = r"[-+]?\s*[$€]?\s*-?\d[\d.,]*\s*%?"
    return float(valores.str.fullmatch(patron).mean())


def usa_coma_decimal(serie: pd.Series) -> bool:
    """True si los números parecen escritos como 3,5 (coma decimal)."""
    valores = serie.dropna().astype(str).str.replace(r"[^0-9,.\-]", "", regex=True)
    coma_decimal = valores.str.contains(r"^-?\d+(?:\.\d{3})*,\d{1,2}$", regex=True).mean()
    punto_miles = valores.str.contains(r"^-?\d{1,3}(?:\.\d{3})+$", regex=True).mean()
    return bool(coma_decimal > 0.5 or punto_miles > 0.5)


def proporcion_fecha(serie: pd.Series) -> float:
    valores = serie.dropna().astype(str).str.strip()
    valores = valores[valores.str.contains(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}", regex=True)]
    total = serie.notna().sum()
    if total == 0 or valores.empty:
        return 0.0
    convertidas = pd.to_datetime(valores, errors="coerce", format="mixed", dayfirst=True)
    return float(convertidas.notna().sum() / total)


def detectar_tipo(serie: pd.Series) -> str:
    no_nulos = serie.dropna()
    if no_nulos.empty:
        return VACIA
    if pd.api.types.is_bool_dtype(serie):
        return BOOLEANA
    if pd.api.types.is_datetime64_any_dtype(serie):
        return FECHA
    unicos = no_nulos.nunique()
    nombre = str(serie.name).lower()
    pista_id = nombre in ("id", "codigo", "código", "documento") or nombre.startswith("id") or nombre.endswith("_id") or " id" in nombre
    if pd.api.types.is_numeric_dtype(serie):
        if pista_id and unicos > 0.9 * len(no_nulos):
            return IDENTIFICADOR
        return NUMERICA
    # Columnas de texto
    if set(no_nulos.astype(str).str.strip().str.lower().unique()) <= {
        "si", "sí", "no", "s", "n", "true", "false", "verdadero", "falso", "yes", "y", "1", "0"
    }:
        return BOOLEANA
    if pista_id or (unicos == len(no_nulos) and len(no_nulos) > 20):
        return IDENTIFICADOR
    if unicos <= max(30, 0.05 * len(no_nulos)):
        return CATEGORICA
    return TEXTO


def sugerencia_tipo(serie: pd.Series) -> str | None:
    """Si una columna de texto 'parece' número o fecha, lo dice."""
    if not es_texto(serie):
        return None
    if proporcion_fecha(serie) >= 0.8:
        return FECHA
    if proporcion_numerica(serie) >= 0.8:
        return NUMERICA
    return None


def perfil_columnas(df: pd.DataFrame) -> pd.DataFrame:
    """Una fila por columna: tipo detectado, nulos, únicos, ejemplo y sugerencia."""
    filas = []
    for col in df.columns:
        serie = df[col]
        tipo = detectar_tipo(serie)
        sugerido = sugerencia_tipo(serie)
        no_nulos = serie.dropna()
        filas.append(
            {
                "columna": col,
                "tipo": f"{ICONOS[tipo]} {tipo}",
                "dtype pandas": str(serie.dtype),
                "nulos": int(serie.isna().sum()),
                "% nulos": round(float(serie.isna().mean() * 100), 1),
                "valores únicos": int(serie.nunique()),
                "ejemplo": str(no_nulos.iloc[0]) if not no_nulos.empty else "",
                "sugerencia": f"Parece {sugerido.lower()}: conviértela" if sugerido else "",
            }
        )
    return pd.DataFrame(filas)


def columnas_por_tipo(df: pd.DataFrame) -> dict[str, list[str]]:
    grupos: dict[str, list[str]] = {t: [] for t in ICONOS}
    for col in df.columns:
        grupos[detectar_tipo(df[col])].append(col)
    return grupos
