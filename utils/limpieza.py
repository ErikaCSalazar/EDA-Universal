"""
Operaciones de limpieza.

Idea clave: cada operación GENERA CÓDIGO PANDAS y la app EJECUTA ese mismo
código. Así lo que ves en pantalla y el script que descargas son idénticos.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

from utils.carga import (
    BOOLEANA,
    CATEGORICA,
    FECHA,
    NUMERICA,
    detectar_tipo,
    es_texto,
    sugerencia_tipo,
    usa_coma_decimal,
)

MARCADORES_NULO = ["", "NA", "N/A", "n/a", "na", "null", "NULL", "None", "none",
                   "nan", "NaN", "-", "--", "?", "sin dato", "Sin dato", "SIN DATO",
                   "ERROR", "error", "#N/A"]

ESTRATEGIAS_NULOS = [
    "Eliminar filas con nulos",
    "Rellenar con la media",
    "Rellenar con la mediana",
    "Rellenar con la moda (valor más frecuente)",
    "Rellenar con un valor fijo",
    "Rellenar con el valor anterior",
    "Interpolar (series de tiempo)",
]
SOLO_NUMERICAS = {
    "Rellenar con la media",
    "Rellenar con la mediana",
    "Interpolar (series de tiempo)",
}

PALABRAS_SI = ["si", "sí", "s", "yes", "y", "true", "verdadero", "1"]
PALABRAS_NO = ["no", "n", "false", "falso", "0"]


@dataclass
class Paso:
    titulo: str
    codigo: str
    filas_antes: int = 0
    filas_despues: int = 0
    columnas_antes: int = 0
    columnas_despues: int = 0
    nulos_antes: int = 0
    nulos_despues: int = 0

    def resumen(self) -> str:
        cambios = []
        if self.filas_antes != self.filas_despues:
            cambios.append(f"filas {self.filas_antes:,} → {self.filas_despues:,}")
        if self.columnas_antes != self.columnas_despues:
            cambios.append(f"columnas {self.columnas_antes} → {self.columnas_despues}")
        if self.nulos_antes != self.nulos_despues:
            cambios.append(f"nulos {self.nulos_antes:,} → {self.nulos_despues:,}")
        return " · ".join(cambios).replace(",", ".") if cambios else "valores transformados"


def c(nombre: str) -> str:
    """Escribe el nombre de una columna como texto seguro para el código."""
    return json.dumps(str(nombre), ensure_ascii=False)


def normalizar_tipos(df: pd.DataFrame) -> pd.DataFrame:
    """Pasa los tipos 'nullable' de pandas (Int64, Float64, string) a tipos
    clásicos para que los gráficos y filtros funcionen sin sorpresas."""
    df = df.copy()
    for col in df.columns:
        serie = df[col]
        if pd.api.types.is_extension_array_dtype(serie) and pd.api.types.is_numeric_dtype(serie):
            if pd.api.types.is_integer_dtype(serie) and not serie.isna().any():
                df[col] = serie.astype("int64")
            else:
                df[col] = serie.astype("float64")
        elif isinstance(serie.dtype, pd.StringDtype) and serie.dtype.na_value is pd.NA:
            df[col] = serie.astype(object).where(serie.notna(), np.nan)
    return df


def ejecutar(df: pd.DataFrame, titulo: str, codigo: str) -> tuple[pd.DataFrame, Paso]:
    """Ejecuta el código pandas generado sobre una copia de df."""
    entorno = {"pd": pd, "np": np, "df": df.copy()}
    exec(codigo, entorno)  # noqa: S102 - código generado por la propia app
    nuevo = normalizar_tipos(entorno["df"])
    paso = Paso(
        titulo=titulo,
        codigo=codigo,
        filas_antes=len(df),
        filas_despues=len(nuevo),
        columnas_antes=df.shape[1],
        columnas_despues=nuevo.shape[1],
        nulos_antes=int(df.isna().sum().sum()),
        nulos_despues=int(nuevo.isna().sum().sum()),
    )
    return nuevo, paso


# --------------------------------------------------------------------------
# Generadores de código (cada uno devuelve: título, código)
# --------------------------------------------------------------------------
def op_eliminar_duplicados(columnas: list[str] | None = None) -> tuple[str, str]:
    if columnas:
        lista = ", ".join(c(x) for x in columnas)
        return (
            f"Eliminar duplicados según {', '.join(columnas)}",
            f"df = df.drop_duplicates(subset=[{lista}])",
        )
    return "Eliminar filas duplicadas", "df = df.drop_duplicates()"


def op_marcadores_nulo(marcadores: list[str]) -> tuple[str, str]:
    lista = ", ".join(repr(m) for m in marcadores)
    codigo = (
        "# Textos que en realidad significan 'no hay dato'\n"
        f"marcadores = [{lista}]\n"
        "for col in df.select_dtypes(include=['object', 'string']).columns:\n"
        "    df[col] = df[col].where(~df[col].astype('string').str.strip().isin(marcadores), np.nan)"
    )
    return "Convertir marcadores (N/A, ?, -, sin dato…) en nulos", codigo


def op_limpiar_nombres() -> tuple[str, str]:
    codigo = (
        "# minúsculas, sin tildes y con guion bajo en lugar de espacios\n"
        "df.columns = (\n"
        "    df.columns.str.strip().str.lower()\n"
        "    .str.normalize('NFKD').str.encode('ascii', 'ignore').str.decode('ascii')\n"
        "    .str.replace(r'[^0-9a-z]+', '_', regex=True).str.strip('_')\n"
        ")"
    )
    return "Limpiar nombres de columnas", codigo


def op_eliminar_columnas(columnas: list[str]) -> tuple[str, str]:
    lista = ", ".join(c(x) for x in columnas)
    return f"Eliminar columnas: {', '.join(columnas)}", f"df = df.drop(columns=[{lista}])"


def op_eliminar_columnas_nulas(umbral_pct: int) -> tuple[str, str]:
    return (
        f"Eliminar columnas con más de {umbral_pct} % de nulos",
        f"df = df.loc[:, df.isna().mean() * 100 <= {umbral_pct}]",
    )


def op_renombrar(actual: str, nuevo: str) -> tuple[str, str]:
    return (
        f"Renombrar '{actual}' → '{nuevo}'",
        f"df = df.rename(columns={{{c(actual)}: {c(nuevo)}}})",
    )


def op_nulos(df: pd.DataFrame, columnas: list[str], estrategia: str, valor: str = "") -> tuple[str, str]:
    if not columnas:
        raise ValueError("Selecciona al menos una columna.")
    if estrategia in SOLO_NUMERICAS:
        no_num = [x for x in columnas if not pd.api.types.is_numeric_dtype(df[x])]
        if no_num:
            raise ValueError(
                f"'{estrategia}' solo sirve para columnas numéricas. "
                f"Estas no lo son: {', '.join(no_num)}. Conviértelas primero en la sección Tipos."
            )
    if estrategia == "Eliminar filas con nulos":
        lista = ", ".join(c(x) for x in columnas)
        return f"Eliminar filas con nulos en {', '.join(columnas)}", f"df = df.dropna(subset=[{lista}])"

    lineas = []
    for col in columnas:
        k = c(col)
        if estrategia == "Rellenar con la media":
            lineas.append(f"df[{k}] = df[{k}].fillna(df[{k}].mean())")
        elif estrategia == "Rellenar con la mediana":
            lineas.append(f"df[{k}] = df[{k}].fillna(df[{k}].median())")
        elif estrategia.startswith("Rellenar con la moda"):
            if df[col].dropna().empty:
                raise ValueError(f"La columna '{col}' está vacía: no tiene moda.")
            lineas.append(f"df[{k}] = df[{k}].fillna(df[{k}].mode().iloc[0])")
        elif estrategia == "Rellenar con un valor fijo":
            if valor == "":
                raise ValueError("Escribe el valor con el que quieres rellenar.")
            dato: object = valor
            if pd.api.types.is_numeric_dtype(df[col]):
                try:
                    num = float(valor.replace(",", "."))
                    dato = int(num) if num.is_integer() else num
                except ValueError as exc:
                    raise ValueError(f"'{col}' es numérica: el valor debe ser un número.") from exc
            lineas.append(f"df[{k}] = df[{k}].fillna({dato!r})")
        elif estrategia == "Rellenar con el valor anterior":
            lineas.append(f"df[{k}] = df[{k}].ffill()")
        elif estrategia == "Interpolar (series de tiempo)":
            lineas.append(f"df[{k}] = df[{k}].interpolate()")
    nombre = estrategia.lower().replace("rellenar con ", "")
    return f"Nulos de {', '.join(columnas)}: {nombre}", "\n".join(lineas)


def op_texto(columnas: list[str], espacios: bool, mayusculas: str, tildes: bool) -> tuple[str, str]:
    if not columnas:
        raise ValueError("Selecciona al menos una columna de texto.")
    metodos = {"Minúsculas": ".str.lower()", "MAYÚSCULAS": ".str.upper()", "Tipo Título": ".str.title()"}
    lineas = []
    for col in columnas:
        cadena = f"df[{c(col)}].astype('string')"
        if espacios:
            cadena += ".str.strip().str.replace(r'\\s+', ' ', regex=True)"
        if mayusculas in metodos:
            cadena += metodos[mayusculas]
        if tildes:
            cadena += ".str.normalize('NFKD').str.encode('ascii', 'ignore').str.decode('ascii')"
        lineas.append(f"df[{c(col)}] = {cadena}")
    return f"Estandarizar texto en {', '.join(columnas)}", "\n".join(lineas)


def op_unificar_variantes(columnas: list[str]) -> tuple[str, str]:
    """'medellin', ' MEDELLIN ', 'Medellín' → la forma más frecuente ('Medellín')."""
    if not columnas:
        raise ValueError("Selecciona al menos una columna de texto.")
    lineas = []
    for col in columnas:
        k = c(col)
        lineas += [
            f"# {col}: agrupa variantes que solo cambian en mayúsculas, tildes o espacios",
            f"texto = df[{k}].astype('string').str.strip()",
            "clave = texto.str.lower().str.normalize('NFKD').str.encode('ascii', 'ignore').str.decode('ascii')",
            "forma_mas_comun = texto.groupby(clave).agg(lambda s: s.value_counts().index[0])",
            f"df[{k}] = clave.map(forma_mas_comun)",
        ]
    return f"Unificar variantes de texto en {', '.join(columnas)}", "\n".join(lineas)


def op_reemplazar(columna: str, viejos: list[str], nuevo: str | None) -> tuple[str, str]:
    if not viejos:
        raise ValueError("Elige al menos un valor para reemplazar.")
    lista = ", ".join(repr(v) for v in viejos)
    destino = "np.nan" if nuevo is None else repr(nuevo)
    return (
        f"Reemplazar en {columna}: {', '.join(map(str, viejos))} → {'nulo' if nuevo is None else nuevo}",
        f"df[{c(columna)}] = df[{c(columna)}].replace([{lista}], {destino})",
    )


def op_convertir(df: pd.DataFrame, columna: str, destino: str, coma_decimal: bool | None = None,
                 dia_primero: bool = True) -> tuple[str, str]:
    k = c(columna)
    if destino == "Número":
        if pd.api.types.is_numeric_dtype(df[columna]):
            return f"Convertir {columna} a número", f"df[{k}] = pd.to_numeric(df[{k}], errors='coerce')"
        if coma_decimal is None:
            coma_decimal = usa_coma_decimal(df[columna])
        if coma_decimal:
            codigo = (
                f"# Formato colombiano: 1.250,5 → quitar puntos de miles y usar punto decimal\n"
                f"df[{k}] = pd.to_numeric(\n"
                f"    df[{k}].astype('string').str.replace(r'[^0-9,\\-]', '', regex=True)"
                f".str.replace(',', '.', regex=False),\n"
                f"    errors='coerce',\n)"
            )
        else:
            codigo = (
                f"# Quitar símbolos como $, % y comas de miles antes de convertir\n"
                f"df[{k}] = pd.to_numeric(\n"
                f"    df[{k}].astype('string').str.replace(r'[^0-9.\\-]', '', regex=True),\n"
                f"    errors='coerce',\n)"
            )
        return f"Convertir {columna} a número", codigo
    if destino == "Fecha":
        if pd.api.types.is_datetime64_any_dtype(df[columna]):
            raise ValueError(f"'{columna}' ya es una fecha.")
        codigo = (
            f"# Primero formato ISO (2025-10-31), luego {'día/mes/año' if dia_primero else 'mes/día/año'}\n"
            f"texto = df[{k}].astype('string').str.strip().str.replace('/', '-')\n"
            f"df[{k}] = pd.to_datetime(texto, errors='coerce', format='ISO8601').fillna(\n"
            f"    pd.to_datetime(texto, errors='coerce', format='mixed', dayfirst={dia_primero})\n)"
        )
        return f"Convertir {columna} a fecha", codigo
    if destino == "Texto":
        return f"Convertir {columna} a texto", f"df[{k}] = df[{k}].astype('string')"
    if destino == "Sí / No":
        codigo = (
            f"mapa = {{**dict.fromkeys({PALABRAS_SI!r}, 'Sí'), **dict.fromkeys({PALABRAS_NO!r}, 'No')}}\n"
            f"df[{k}] = df[{k}].astype('string').str.strip().str.lower().map(mapa)"
        )
        return f"Unificar {columna} como Sí / No", codigo
    raise ValueError(f"Destino desconocido: {destino}")


def op_rango(columna: str, minimo: float, maximo: float, accion: str) -> tuple[str, str]:
    k = c(columna)
    if minimo > maximo:
        raise ValueError("El mínimo no puede ser mayor que el máximo.")
    if accion == "Eliminar la fila":
        codigo = f"df = df[df[{k}].between({minimo!r}, {maximo!r}) | df[{k}].isna()]"
    else:
        codigo = f"df[{k}] = df[{k}].where(df[{k}].between({minimo!r}, {maximo!r}))"
    return f"Rango válido de {columna}: {minimo} a {maximo} ({accion.lower()})", codigo


def op_atipicos(columnas: list[str], accion: str, factor: float = 1.5) -> tuple[str, str]:
    if not columnas:
        raise ValueError("Selecciona al menos una columna numérica.")
    lineas = [f"# Método IQR: atípico si está fuera de [Q1 - {factor}·IQR, Q3 + {factor}·IQR]"]
    for col in columnas:
        k = c(col)
        lineas += [
            f"q1, q3 = df[{k}].quantile([0.25, 0.75])",
            f"limite_inf, limite_sup = q1 - {factor} * (q3 - q1), q3 + {factor} * (q3 - q1)",
        ]
        if accion == "Eliminar la fila":
            lineas.append(f"df = df[df[{k}].between(limite_inf, limite_sup) | df[{k}].isna()]")
        elif accion == "Recortar al límite":
            lineas.append(f"df[{k}] = df[{k}].clip(limite_inf, limite_sup)")
        else:
            lineas.append(f"df[{k}] = df[{k}].where(df[{k}].between(limite_inf, limite_sup))")
    return f"Atípicos en {', '.join(columnas)}: {accion.lower()}", "\n".join(lineas)


OPERADORES = {"+ suma": "+", "− resta": "-", "× multiplicación": "*", "÷ división": "/"}


def op_columna_operacion(nombre: str, a: str, operador: str, b: str | None, constante: float | None) -> tuple[str, str]:
    if not nombre:
        raise ValueError("Escribe el nombre de la nueva columna.")
    simbolo = OPERADORES[operador]
    derecha = f"df[{c(b)}]" if b else repr(constante)
    return f"Nueva columna {nombre} = {a} {simbolo} {b or constante}", f"df[{c(nombre)}] = df[{c(a)}] {simbolo} {derecha}"


PARTES_FECHA = {
    "Año": ".dt.year",
    "Mes (número)": ".dt.month",
    "Año-mes (2025-03)": ".dt.to_period('M').astype('string')",
    "Día de la semana": ".dt.dayofweek.map({0: 'Lunes', 1: 'Martes', 2: 'Miércoles', 3: 'Jueves', 4: 'Viernes', 5: 'Sábado', 6: 'Domingo'})",
    "Hora": ".dt.hour",
}


def op_columna_fecha(nombre: str, columna: str, parte: str) -> tuple[str, str]:
    if not nombre:
        raise ValueError("Escribe el nombre de la nueva columna.")
    return (
        f"Nueva columna {nombre} = {parte.lower()} de {columna}",
        f"df[{c(nombre)}] = df[{c(columna)}]{PARTES_FECHA[parte]}",
    )


def op_diferencia_fechas(nombre: str, inicio: str, fin: str) -> tuple[str, str]:
    if not nombre:
        raise ValueError("Escribe el nombre de la nueva columna.")
    return (
        f"Nueva columna {nombre} = días entre {inicio} y {fin}",
        f"df[{c(nombre)}] = (df[{c(fin)}] - df[{c(inicio)}]).dt.days",
    )


def op_rangos(nombre: str, columna: str, grupos: int) -> tuple[str, str]:
    if not nombre:
        raise ValueError("Escribe el nombre de la nueva columna.")
    return (
        f"Nueva columna {nombre} = {columna} agrupada en {grupos} rangos",
        f"df[{c(nombre)}] = pd.cut(df[{c(columna)}], bins={grupos}).astype('string')",
    )


# --------------------------------------------------------------------------
# Limpieza automática (un clic)
# --------------------------------------------------------------------------
def limpieza_automatica(
    df: pd.DataFrame, umbral_columnas: int = 60
) -> tuple[pd.DataFrame, list[Paso], list[pd.DataFrame]]:
    """Devuelve el DataFrame limpio, los pasos aplicados y el estado previo a cada paso."""
    pasos: list[Paso] = []
    estados: list[pd.DataFrame] = []

    def aplicar(titulo_codigo: tuple[str, str]) -> None:
        nonlocal df
        estados.append(df)
        df, paso = ejecutar(df, *titulo_codigo)
        pasos.append(paso)

    textos = [x for x in df.columns if es_texto(df[x])]
    if textos:
        aplicar(op_texto(textos, espacios=True, mayusculas="Sin cambios", tildes=False))
        aplicar(op_marcadores_nulo(MARCADORES_NULO))

    for col in list(df.columns):
        sugerido = sugerencia_tipo(df[col])
        if sugerido == NUMERICA:
            aplicar(op_convertir(df, col, "Número"))
        elif sugerido == FECHA:
            aplicar(op_convertir(df, col, "Fecha"))

    booleanas = [x for x in df.columns if es_texto(df[x]) and detectar_tipo(df[x]) == BOOLEANA]
    for col in booleanas:
        aplicar(op_convertir(df, col, "Sí / No"))

    categoricas = [x for x in df.columns if es_texto(df[x]) and detectar_tipo(df[x]) == CATEGORICA]
    if categoricas:
        aplicar(op_unificar_variantes(categoricas))

    if df.duplicated().any():
        aplicar(op_eliminar_duplicados())

    if (df.isna().mean() * 100 > umbral_columnas).any():
        aplicar(op_eliminar_columnas_nulas(umbral_columnas))

    numericas = [x for x in df.columns if pd.api.types.is_numeric_dtype(df[x]) and df[x].isna().any()]
    if numericas:
        aplicar(op_nulos(df, numericas, "Rellenar con la mediana"))

    cat_nulos = [
        x for x in df.columns
        if es_texto(df[x]) and df[x].isna().any() and detectar_tipo(df[x]) in (CATEGORICA, BOOLEANA)
    ]
    if cat_nulos:
        aplicar(op_nulos(df, cat_nulos, "Rellenar con la moda (valor más frecuente)"))

    return df, pasos, estados


def script_completo(codigo_lectura: str, pasos: list[Paso]) -> str:
    """Arma un script .py que reproduce toda la limpieza."""
    partes = [
        '"""Script de limpieza generado con el Dashboard EDA universal."""',
        "import numpy as np",
        "import pandas as pd",
        "",
        "# 1. Cargar los datos",
        codigo_lectura,
        'print("Forma inicial:", df.shape)',
    ]
    for i, paso in enumerate(pasos, start=2):
        partes += ["", f"# {i}. {paso.titulo}", paso.codigo]
    partes += [
        "",
        'print("Forma final:", df.shape)',
        'print(df.isna().sum())',
        'df.to_csv("datos_limpios.csv", index=False)',
    ]
    return "\n".join(partes) + "\n"
