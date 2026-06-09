"""
Copiloto Operativo Mercaldas — UI (Streamlit).
Monta el motor determinista + el copiloto. Muestra SIEMPRE la evidencia y, en vista
pública, OCULTA proveedor/precio/margen (R17). Correr:  streamlit run app.py
"""
import pandas as pd
import streamlit as st

import engine
import copiloto
import resumen_ejecutivo
import llm

st.set_page_config(page_title="Copiloto Operativo Mercaldas", page_icon="🛒", layout="wide")

CONFIDENCIAL = ["proveedor", "margen_14d", "margen_cop", "precio"]


@st.cache_data
def _datos():
    return engine.cargar()


def _ocultar(df, interna):
    if df is None or not hasattr(df, "columns"):
        return df
    if interna:
        return df
    return df[[c for c in df.columns if c not in CONFIDENCIAL]]


d = _datos()

# ---------------- Sidebar ----------------
st.sidebar.title("🛒 Copiloto Operativo")
st.sidebar.caption("Mercaldas · Comercial e Inventario")
interna = st.sidebar.toggle("Vista interna (datos confidenciales)", value=False,
                            help="R17: en vista pública se ocultan proveedor, precio y margen.")
usar_llm = st.sidebar.toggle("Usar IA para redactar (Groq)", value=llm.disponible(),
                             help="El LLM solo traduce a lenguaje de negocio; los cálculos son deterministas.")
st.sidebar.divider()
k = resumen_ejecutivo.kpis(d)
st.sidebar.metric("Alertas de quiebre", k["alertas_quiebre"])
st.sidebar.metric("Sobrestock perecedero", k["alertas_sobrestock"])
st.sidebar.metric("Forecast baja confianza", k["forecast_baja_confianza"])
st.sidebar.caption(f"Corte: {k['hoy']} · {k['pdvs']} PDV · {k['plus']} PLU")

# ---------------- Main ----------------
st.title("Copiloto Operativo — decisiones de comercial e inventario")
st.caption("Cálculos 100% deterministas (Pandas, reglas R1–R11) · el LLM solo traduce a negocio · sin inventar datos.")

tab_cop, tab_alertas, tab_resumen = st.tabs(["🤖 Copiloto", "🚨 Alertas", "📊 Resumen ejecutivo"])

with tab_cop:
    st.subheader("Pregúntale al copiloto")
    cols = st.columns(3)
    seleccion = None
    for i, (kq, q) in enumerate(copiloto.PREGUNTAS.items()):
        if cols[i % 3].button(q, key=f"q{kq}", use_container_width=True):
            seleccion = kq
    libre = st.chat_input("O escribe tu pregunta…")
    pregunta = libre or seleccion

    if pregunta:
        with st.spinner("Calculando con el motor determinista…"):
            r = copiloto.responder(pregunta, d, usar_llm=usar_llm)
        st.markdown(f"#### {r['titulo']}")
        st.markdown(r["texto"])
        if r["df"] is not None and hasattr(r["df"], "empty") and not r["df"].empty:
            st.dataframe(_ocultar(r["df"], interna), use_container_width=True, hide_index=True)
        if r["evidencia"]:
            with st.expander(f"🔎 Evidencia ({len(r['evidencia'])}) — dato que respalda la respuesta (R14)"):
                for e in r["evidencia"]:
                    st.write("•", e)
        st.caption(f"Fuente de la redacción: {r['fuente']}  ·  Cálculo: motor determinista (Pandas)")

with tab_alertas:
    st.subheader("Alertas priorizadas (R10/R11)")
    al = engine.construir_alertas(d)
    if al.empty:
        st.info("Sin alertas en el corte actual.")
    else:
        c1, c2, c3 = st.columns(3)
        tipo = c1.multiselect("Tipo", sorted(al["tipo"].unique()), default=list(al["tipo"].unique()))
        area = c2.multiselect("Área", sorted(al["area"].unique()), default=list(al["area"].unique()))
        prio = c3.multiselect("Prioridad", sorted(al["prioridad"].unique()), default=list(al["prioridad"].unique()))
        f = al[al["tipo"].isin(tipo) & al["area"].isin(area) & al["prioridad"].isin(prio)]
        st.caption(f"{len(f)} alertas")
        st.dataframe(_ocultar(f, interna), use_container_width=True, hide_index=True)

with tab_resumen:
    st.subheader("Resumen ejecutivo para gerencia")
    st.text(resumen_ejecutivo.resumen_texto(d))
    st.caption("Generado a partir del motor determinista; redactable por IA en lenguaje de negocio.")
