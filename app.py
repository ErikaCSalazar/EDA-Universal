"""
Dashboard EDA universal
=======================
Sube cualquier CSV (o Excel), diagnostica su calidad, límpialo paso a paso
y explóralo con filtros, tablas dinámicas y gráficos interactivos.

Ejecutar:  streamlit run app.py
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from utils import carga, diagnostico, graficos, limpieza, reporte_pdf
from utils.carga import (
    BOOLEANA, CATEGORICA, FECHA, IDENTIFICADOR, NUMERICA, TEXTO,
    columnas_por_tipo, detectar_tipo, es_texto,
)
from utils.graficos import AGREGACIONES, CONTEO, FRECUENCIAS, estilo

st.set_page_config(page_title="Dashboard EDA universal", page_icon="📊", layout="wide")

# ============================================================================
# Estilos
# ============================================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');

    :root {
        --navy: #142B3B;
        --navy-soft: #203E50;
        --teal: #0F8B8D;
        --teal-light: #DDF3F0;
        --ink: #243746;
        --muted: #6B7C89;
        --surface: #FFFFFF;
        --surface-soft: #F3F7F8;
        --border: #DCE6E9;
        --accent: #D49A42;
    }

    html, body, [class*="css"] {
        font-family: "DM Sans", sans-serif;
        color: var(--ink);
    }

    .stApp {
        background:
            radial-gradient(circle at 4% 0%, rgba(15,139,141,.07), transparent 25%),
            linear-gradient(180deg, #F5F8F9 0%, #EEF3F5 100%);
    }

    .main .block-container {
        max-width: 1500px;
        padding-top: 1.6rem;
        padding-bottom: 3rem;
    }

    /* Encabezado principal */
    .encabezado {
        position: relative;
        overflow: hidden;
        border: 1px solid rgba(255,255,255,.12);
        border-radius: 22px;
        padding: 2rem 2.3rem;
        color: white;
        margin-bottom: 1.5rem;
        background: linear-gradient(118deg, #142B3B 0%, #1D4857 62%, #0F8B8D 100%);
        box-shadow: 0 16px 38px rgba(20,43,59,.15);
    }
    .encabezado:after {
        content: "";
        position: absolute;
        width: 240px;
        height: 240px;
        right: -65px;
        top: -115px;
        border: 1px solid rgba(255,255,255,.14);
        border-radius: 50%;
        box-shadow: 0 0 0 28px rgba(255,255,255,.035),
                    0 0 0 58px rgba(255,255,255,.025);
        pointer-events: none;
    }
    .encabezado h1 {
        position: relative;
        z-index: 1;
        margin: 0;
        font-family: "Manrope", sans-serif;
        font-size: clamp(1.8rem, 3.5vw, 2.65rem);
