"""
COPILOTO — orquesta las 6 preguntas operativas.

Patrón: el MOTOR determinista (engine.py) calcula TODO; el LLM (llm.py) SOLO
redacta en lenguaje de negocio (R13) citando la evidencia (R14). Si el LLM no está
disponible, se responde con una PLANTILLA determinista (NFR-5). Si falta el dato,
se declara y se escala a humano (R16).
"""
from __future__ import annotations
import pandas as pd
import engine
import resumen_ejecutivo
import llm

PREGUNTAS = {
    "1": "¿Qué productos tienen riesgo de quiebre esta semana por punto de venta?",
    "2": "¿Qué PLUs tienen sobrestock con baja rotación?",
    "3": "¿Qué productos deberían revisarse con prioridad por el área de compras?",
    "4": "¿Qué situaciones requieren una alerta automática?",
    "5": "¿Qué explicación se le puede dar a gerencia en lenguaje de negocio?",
    "6": "¿Qué tareas se podrían automatizar con agentes de IA?",
}

SYSTEM = (
    "Eres el Copiloto Operativo de Mercaldas para comercial e inventario. "
    "Traduce los datos a lenguaje de negocio claro para jefes de área NO técnicos. "
    "REGLAS ESTRICTAS: usa SOLO los datos que te entrego; NO inventes cifras ni productos; "
    "cita la evidencia (PDV, PLU, stock); NO omitas cifras relevantes del resumen (cuando existan: "
    "alertas de quiebre, sobrestock, prioridad máxima y productos con forecast de baja confianza); "
    "sugiere escalar a un humano ÚNICAMENTE si faltan datos para responder — si los datos están, "
    "responde directo SIN ofrecer escalar; no expongas datos de proveedores, precios ni márgenes. "
    "Sé conciso y accionable."
)


# ----------------------- Handlers deterministas (datos + evidencia) -----------------------
def _payload(titulo, df, evidencia, fallback, area=None):
    return {"titulo": titulo, "df": df, "evidencia": evidencia, "fallback": fallback, "area": area}


def p1(d):
    al = engine.construir_alertas(d)
    q = al[al["tipo"] == "QUIEBRE"] if not al.empty else al
    if q.empty:
        return _payload("Riesgo de quiebre por PDV", q, [], "No hay productos en riesgo de quiebre en el corte actual.")
    porpdv = q.groupby("pdv")["plu"].count().to_dict()
    ev = q.head(8)["evidencia"].tolist()
    fb = "Riesgo de quiebre por punto de venta:\n" + "\n".join(f"  {k}: {v} productos" for k, v in porpdv.items())
    return _payload("Riesgo de quiebre por PDV", q[["prioridad", "pdv", "plu", "producto", "grupo", "stock_actual", "stock_minimo", "reglas", "proveedor"]], ev, fb, "COMPRAS")


def p2(d):
    m = engine.metricas(d)
    sob = engine.alertas_sobrestock(m, d)
    sob = sob[sob["tipo"] == "SOBRESTOCK"] if not sob.empty else sob
    rot = engine.baja_rotacion(m)
    ev = (sob.head(5)["evidencia"].tolist() if not sob.empty else [])
    if sob.empty and rot.empty:
        return _payload("Sobrestock y baja rotación", rot, [], "No se detecta sobrestock de perecederos ni baja rotación significativa en el corte.")
    fb = f"Sobrestock de perecederos: {0 if sob.empty else len(sob)} casos. Baja rotación (R5): {len(rot)} casos."
    df = sob[["prioridad", "pdv", "plu", "producto", "grupo", "stock_actual", "stock_minimo"]] if not sob.empty else rot
    return _payload("Sobrestock y baja rotación", df, ev, fb, "OPERACIONES")


def p3(d):
    al = engine.construir_alertas(d)
    comp = al[al["area"] == "COMPRAS"] if not al.empty else al
    if comp.empty:
        return _payload("Prioridad para Compras", comp, [], "No hay productos prioritarios para compras en el corte.")
    top = comp.head(10)
    return _payload("Prioridad para Compras", top[["prioridad", "pdv", "plu", "producto", "grupo", "stock_actual", "stock_minimo", "reglas", "proveedor"]],
                    top.head(6)["evidencia"].tolist(),
                    "Top productos a revisar por Compras (orden de prioridad R10/R11): " + ", ".join(top.head(5)["producto"]), "COMPRAS")


def p4(d):
    al = engine.construir_alertas(d)
    if al.empty:
        return _payload("Alertas automáticas", al, [], "Sin situaciones que requieran alerta automática.")
    autom = al[al["prioridad"].isin(["MÁXIMA", "CRITICO", "URGENTE"])]
    por_area = autom.groupby("area")["plu"].count().to_dict()
    fb = "Situaciones que disparan alerta automática (por área destinataria, R15):\n" + \
         "\n".join(f"  {a}: {n} alertas" for a, n in por_area.items())
    return _payload("Alertas automáticas", autom[["prioridad", "area", "pdv", "plu", "producto", "grupo", "reglas"]],
                    autom.head(6)["evidencia"].tolist(), fb)


def p5(d):
    txt = resumen_ejecutivo.resumen_texto(d)
    return _payload("Explicación para gerencia", None, [], txt)


def p6(d):
    al = engine.construir_alertas(d)
    n = 0 if al.empty else len(al)
    fb = (
        "Tareas automatizables con agentes de IA (priorizadas por impacto):\n"
        "  1. Monitor diario de quiebre/sobrestock que corre el motor cada mañana y empuja "
        f"las alertas priorizadas (hoy serían {n}) a Teams/correo por área (Compras, Operaciones, Inventarios).\n"
        "  2. Sugerencia de reposición: para cada quiebre, proponer cantidad usando forecast 7d "
        "(con aviso cuando la confianza es baja).\n"
        "  3. Lector de comentarios de administradores: clasifica texto libre y escala incidencias "
        "de proveedor o exhibición.\n"
        "  4. Resumen ejecutivo automático para gerencia (lenguaje de negocio).\n"
        "  5. Copiloto conversacional (este) para consultas ad-hoc del equipo."
    )
    return _payload("Qué automatizar con agentes", None, [], fb)


HANDLERS = {"1": p1, "2": p2, "3": p3, "4": p4, "5": p5, "6": p6}


def _clasificar(texto: str) -> str:
    t = texto.lower()
    if any(k in t for k in ["quiebre", "agot", "se acaba"]):
        return "1"
    if any(k in t for k in ["sobrestock", "rotaci", "merma", "vence"]):
        return "2"
    if any(k in t for k in ["compras", "reponer", "reposici", "priorida"]):
        return "3"
    if any(k in t for k in ["alerta", "autom"]):
        return "4"
    if any(k in t for k in ["gerencia", "negocio", "explica", "resumen"]):
        return "5"
    if any(k in t for k in ["automatizar", "agente", "tareas"]):
        return "6"
    return "5"


def responder(pregunta: str, d: dict | None = None, usar_llm: bool = True) -> dict:
    """Devuelve {titulo, texto, df, evidencia, fuente, area}. El texto lo redacta el LLM
    (o plantilla si no hay LLM). Los datos SIEMPRE vienen del motor determinista."""
    d = d or engine.cargar()
    key = pregunta if pregunta in HANDLERS else _clasificar(pregunta)
    pl = HANDLERS[key](d)

    fuente = "plantilla"
    texto = pl["fallback"]
    if usar_llm and llm.disponible():
        try:
            datos = pl["fallback"]
            if pl["evidencia"]:
                datos += "\n\nEvidencia:\n" + "\n".join(f"- {e}" for e in pl["evidencia"])
            texto = llm.chat(SYSTEM, f"Pregunta: {PREGUNTAS.get(key, pregunta)}\n\nDatos calculados (no inventes nada más):\n{datos}")
            fuente = "LLM (Groq)"
        except Exception:
            fuente = "plantilla (LLM no disponible)"  # NFR-5

    return {"titulo": pl["titulo"], "texto": texto, "df": pl["df"],
            "evidencia": pl["evidencia"], "fuente": fuente, "area": pl["area"]}


if __name__ == "__main__":
    d = engine.cargar()
    for k in PREGUNTAS:
        r = responder(k, d, usar_llm=False)
        print(f"\n=== P{k}: {PREGUNTAS[k]}  [{r['fuente']}] ===")
        print(r["texto"])
        if r["df"] is not None and not r["df"].empty:
            print(f"... tabla con {len(r['df'])} filas")
