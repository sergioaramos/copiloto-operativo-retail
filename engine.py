"""
Copiloto Operativo Mercaldas — MOTOR DETERMINISTA (Pandas).

TODA la lógica crítica vive aquí (quiebre, sobrestock, rotación, priorización),
siguiendo las 17 reglas de negocio R1–R17. El LLM NO calcula nada de esto
(ver copiloto.py): solo traduce a lenguaje de negocio.

Decisiones documentadas (spec):
  D-1  "media histórica" = venta diaria promedio sobre los días entregados (45).
  D-2  "hoy" = fecha máxima del snapshot de saldos (no hay reloj en vivo).
Garantías: determinismo (NFR-1), trazabilidad/evidencia por alerta (R14),
no inventar datos (R12 → si falta el dato, la regla no dispara).

Ejecutar:  python engine.py        # resumen de alertas sobre los datos reales
"""
from __future__ import annotations
import os
import pandas as pd

DATA = os.path.join(os.path.dirname(__file__), "data")
PERECEDEROS = {"FRUVER", "CARNES"}


# ----------------------------- Carga -----------------------------
def cargar() -> dict[str, pd.DataFrame]:
    """Lee los CSV limpios de data/ y devuelve el dict de DataFrames."""
    return {
        "ventas": pd.read_csv(f"{DATA}/ventas.csv", parse_dates=["fecha"]),
        "saldos": pd.read_csv(f"{DATA}/saldos.csv", parse_dates=["fecha"]),
        "forecast": pd.read_csv(f"{DATA}/forecast.csv", parse_dates=["fecha_corte"]),
        "comentarios": pd.read_csv(f"{DATA}/comentarios.csv", parse_dates=["fecha"]),
    }


def _saldo_actual(saldos: pd.DataFrame) -> pd.DataFrame:
    """FR-2: última foto de inventario por PDV×PLU (snapshot más reciente)."""
    idx = saldos.groupby(["pdv", "plu"])["fecha"].idxmax()
    return saldos.loc[idx].reset_index(drop=True)


# ----------------------- Métricas base (deterministas) -----------------------
def metricas(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Tabla maestra por PDV×PLU con todo lo necesario para las reglas."""
    saldo = _saldo_actual(d["saldos"])
    hoy = pd.to_datetime(d["saldos"]["fecha"]).max()  # D-2
    ventas = d["ventas"].copy()
    if ventas.empty:
        ventas = pd.DataFrame(columns=["fecha", "pdv", "plu", "venta_unidades", "venta_bruta", "margen_cop"])
    dias_periodo = max((ventas["fecha"].max() - ventas["fecha"].min()).days + 1, 1) if not ventas.empty else 1

    tot = ventas.groupby(["pdv", "plu"])["venta_unidades"].sum().rename("ud_periodo")
    media_hist = (tot / dias_periodo).rename("venta_diaria_hist")  # D-1
    corte20 = hoy - pd.Timedelta(days=20)
    rec = (ventas[ventas["fecha"] > corte20].groupby(["pdv", "plu"])["venta_unidades"].sum() / 20
           ).rename("venta_diaria_reciente")
    corte14 = hoy - pd.Timedelta(days=14)
    vb14 = ventas[ventas["fecha"] > corte14].groupby(["pdv", "plu"])["venta_bruta"].sum().rename("venta_bruta_14d")
    margen14 = ventas[ventas["fecha"] > corte14].groupby(["pdv", "plu"])["margen_cop"].sum().rename("margen_14d")
    ult_venta = ventas.groupby(["pdv", "plu"])["fecha"].max().rename("ultima_venta")

    fc_cols = ["demanda_forecast_7d", "demanda_forecast_30d", "wmape_modelo", "confianza"]
    fc = d["forecast"].set_index(["pdv", "plu"])[fc_cols] if not d["forecast"].empty else pd.DataFrame(columns=fc_cols)

    m = saldo.set_index(["pdv", "plu"]).join([media_hist, rec, vb14, margen14, ult_venta, fc]).reset_index()
    m["venta_diaria_reciente"] = m["venta_diaria_reciente"].fillna(0)
    m["venta_diaria_hist"] = m["venta_diaria_hist"].fillna(0)
    # cobertura proyectada (R2). Si no hay forecast → inf (R12: no se inventa).
    m["demanda_diaria_fc"] = pd.to_numeric(m.get("demanda_forecast_7d"), errors="coerce") / 7
    m["dias_cobertura"] = m.apply(
        lambda r: (r["stock_actual"] / r["demanda_diaria_fc"])
        if pd.notna(r["demanda_diaria_fc"]) and r["demanda_diaria_fc"] > 0 else float("inf"),
        axis=1,
    )
    m["dias_sin_venta"] = (hoy - m["ultima_venta"]).dt.days
    m["hoy"] = hoy
    return m


# ----------------------- Cruce con comentarios (R3, R4) -----------------------
def _comentarios_recientes(d, hoy, dias=3):
    c = d["comentarios"]
    if c.empty:
        return c
    return c[pd.to_datetime(c["fecha"]) >= hoy - pd.Timedelta(days=dias)]


def _plus_proveedor_con_problema(d) -> set[int]:
    """R4: PLUs cuyo proveedor reporta no-entrega / problema logístico."""
    c = d["comentarios"]
    if c.empty:
        return set()
    kw = c["comentario"].astype(str).str.contains(
        "no entreg|no lleg|problema log|incumpl|falt|no cumpl|retras", case=False, na=False)
    sel = c[(c["categoria_comentario"] == "PROVEEDOR") | kw]
    return set(pd.to_numeric(sel["plu"], errors="coerce").dropna().astype(int))


# ----------------------- Reglas de quiebre (R1–R4) -----------------------
def alertas_quiebre(m: pd.DataFrame, d: dict) -> pd.DataFrame:
    hoy = m["hoy"].iloc[0] if not m.empty else None
    com3 = _comentarios_recientes(d, hoy, 3)
    alerta_keys = set()
    if not com3.empty:
        a = com3[com3["categoria_comentario"] == "ALERTA_STOCK"]
        alerta_keys = set(zip(a["pdv"], pd.to_numeric(a["plu"], errors="coerce").astype("Int64")))
    plus_prov = _plus_proveedor_con_problema(d)

    filas = []
    for _, r in m.iterrows():
        motivos, reglas = [], []
        if r["stock_actual"] < r["stock_minimo"]:                       # R1
            motivos.append(f"stock {int(r['stock_actual'])} < mínimo {int(r['stock_minimo'])}")
            reglas.append("R1")
        if r["grupo"] == "FRUVER" and r["dias_cobertura"] < 3:          # R2
            motivos.append(f"cobertura {r['dias_cobertura']:.1f} días (<3) según forecast 7d")
            reglas.append("R2")
        if not motivos:
            continue
        nivel = "CRITICO" if (r["estado_producto"] == "CRITICO" or "R2" in reglas) else "ALTO"
        if int(r["plu"]) in plus_prov and nivel != "CRITICO":           # R4
            nivel = "CRITICO"; motivos.append("proveedor con problema de entrega (escala R4)"); reglas.append("R4")
        prioridad = nivel
        if r["estado_producto"] in ("CRITICO", "BAJO") and (r["pdv"], pd.array([int(r["plu"])], dtype="Int64")[0]) in alerta_keys:
            prioridad = "MÁXIMA"; reglas.append("R3")                   # R3
        filas.append({
            "tipo": "QUIEBRE", "prioridad": prioridad, "nivel": nivel,
            "pdv": r["pdv"], "plu": int(r["plu"]), "producto": r["producto"], "grupo": r["grupo"],
            "stock_actual": int(r["stock_actual"]), "stock_minimo": int(r["stock_minimo"]),
            "dias_cobertura": (round(float(r["dias_cobertura"]), 1) if r["dias_cobertura"] != float("inf") else None),
            "venta_bruta_14d": float(r.get("venta_bruta_14d") or 0), "margen_14d": float(r.get("margen_14d") or 0),
            "proveedor": r["proveedor"], "area": "COMPRAS", "reglas": "+".join(reglas),
            "evidencia": f"PDV {r['pdv']} · PLU {int(r['plu'])} {r['producto']} · {'; '.join(motivos)} · foto {pd.Timestamp(r['hoy']).date()}",
        })
    return pd.DataFrame(filas)


# ----------------------- Sobrestock / improductivo (R6, R7) -----------------------
def alertas_sobrestock(m: pd.DataFrame, d: dict | None = None) -> pd.DataFrame:
    filas = []
    for _, r in m.iterrows():
        if r["estado_producto"] == "SOBRESTOCK" and r["grupo"] in PERECEDEROS:   # R6
            filas.append({
                "tipo": "SOBRESTOCK", "prioridad": "URGENTE", "nivel": "URGENTE",
                "pdv": r["pdv"], "plu": int(r["plu"]), "producto": r["producto"], "grupo": r["grupo"],
                "stock_actual": int(r["stock_actual"]), "stock_minimo": int(r["stock_minimo"]),
                "dias_cobertura": None, "venta_bruta_14d": float(r.get("venta_bruta_14d") or 0),
                "margen_14d": float(r.get("margen_14d") or 0), "proveedor": r["proveedor"],
                "area": "OPERACIONES", "reglas": "R6",
                "evidencia": f"PDV {r['pdv']} · PLU {int(r['plu'])} {r['producto']} ({r['grupo']}) SOBRESTOCK perecedero · riesgo merma · foto {pd.Timestamp(r['hoy']).date()}",
            })
        dsv = r.get("dias_sin_venta")
        if pd.notna(dsv) and dsv > 15 and r["stock_actual"] > 3 * r["stock_minimo"]:   # R7
            filas.append({
                "tipo": "IMPRODUCTIVO", "prioridad": "MEDIA", "nivel": "MEDIA",
                "pdv": r["pdv"], "plu": int(r["plu"]), "producto": r["producto"], "grupo": r["grupo"],
                "stock_actual": int(r["stock_actual"]), "stock_minimo": int(r["stock_minimo"]),
                "dias_cobertura": None, "venta_bruta_14d": float(r.get("venta_bruta_14d") or 0),
                "margen_14d": float(r.get("margen_14d") or 0), "proveedor": r["proveedor"],
                "area": "INVENTARIOS", "reglas": "R7",
                "evidencia": f"PDV {r['pdv']} · PLU {int(r['plu'])} {r['producto']} · {int(dsv)} días sin venta y stock {int(r['stock_actual'])} > 3× mínimo {int(r['stock_minimo'])}",
            })
    return pd.DataFrame(filas)


# ----------------------- Baja rotación (R5) -----------------------
def baja_rotacion(m: pd.DataFrame) -> pd.DataFrame:
    mask = (m["venta_diaria_hist"] > 0) & (m["venta_diaria_reciente"] < 0.20 * m["venta_diaria_hist"])
    out = m.loc[mask, ["pdv", "plu", "producto", "grupo", "venta_diaria_hist",
                       "venta_diaria_reciente", "stock_actual", "stock_minimo", "proveedor"]].copy()
    if out.empty:
        return out
    out["caida_pct"] = (1 - out["venta_diaria_reciente"] / out["venta_diaria_hist"]) * 100
    return out.sort_values("caida_pct", ascending=False).reset_index(drop=True)


# ----------------------- Confianza forecast (R8, R9) -----------------------
def confianza_forecast(m: pd.DataFrame) -> pd.DataFrame:
    out = m.copy()
    out["advertencia_forecast"] = None
    w = pd.to_numeric(out["wmape_modelo"], errors="coerce")
    out.loc[w > 0.70, "advertencia_forecast"] = "Forecast de baja confianza — validar con datos reales antes de comprar (R8)"
    out.loc[(out["grupo"] == "FRUVER") & (w > 0.60), "advertencia_forecast"] = "FRUVER con WMAPE>0.60 — usar venta real últimos 7 días en vez del forecast (R9)"
    return out.loc[out["advertencia_forecast"].notna(),
                   ["pdv", "plu", "producto", "grupo", "wmape_modelo", "confianza", "advertencia_forecast"]].reset_index(drop=True)


# ----------------------- Priorización (R10, R11) -----------------------
def _clave_orden(row) -> int:
    if row["tipo"] == "QUIEBRE" and row["grupo"] == "FRUVER":
        return 1
    if row["tipo"] == "QUIEBRE" and (row.get("margen_14d") or 0) > 0:
        return 2
    if row["tipo"] == "SOBRESTOCK":
        return 3
    if row["tipo"] == "IMPRODUCTIVO":
        return 4
    return 5


def construir_alertas(d: dict | None = None) -> pd.DataFrame:
    d = d or cargar()
    m = metricas(d)
    partes = [p for p in (alertas_quiebre(m, d), alertas_sobrestock(m, d)) if not p.empty]
    if not partes:
        return pd.DataFrame()
    al = pd.concat(partes, ignore_index=True)
    pr = {"MÁXIMA": 0, "CRITICO": 1, "URGENTE": 1, "ALTO": 2, "MEDIA": 3}
    al["_p"] = al["prioridad"].map(pr).fillna(4)
    al["_t"] = al.apply(_clave_orden, axis=1)
    al = al.sort_values(["_p", "_t", "venta_bruta_14d", "plu"],
                        ascending=[True, True, False, True]).drop(columns=["_p", "_t"]).reset_index(drop=True)
    return al


if __name__ == "__main__":
    d = cargar()
    m = metricas(d)
    al = construir_alertas(d)
    print(f"PDVs={d['saldos']['pdv'].nunique()}  PLUs={d['saldos']['plu'].nunique()}  hoy={pd.Timestamp(m['hoy'].iloc[0]).date()}")
    print(f"\nALERTAS: {len(al)}")
    if not al.empty:
        print(al["tipo"].value_counts().to_string())
        print("\nTOP 10 PRIORIZADAS (R10/R11):")
        print(al[["prioridad", "tipo", "pdv", "plu", "producto", "grupo", "area", "reglas"]].head(10).to_string(index=False))
    print("\nBAJA ROTACIÓN (R5):", len(baja_rotacion(m)))
    print("FORECAST BAJA CONFIANZA (R8/R9):", len(confianza_forecast(m)))
