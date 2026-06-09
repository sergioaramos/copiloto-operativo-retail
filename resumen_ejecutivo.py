"""
Resumen ejecutivo para gerencia (FR-17). KPIs + prioridades + acciones por área,
en lenguaje de negocio. Todos los números salen del motor determinista.
"""
from __future__ import annotations
import pandas as pd
import engine


def kpis(d: dict | None = None) -> dict:
    d = d or engine.cargar()
    m = engine.metricas(d)
    al = engine.construir_alertas(d)
    saldo = engine._saldo_actual(d["saldos"])
    return {
        "hoy": str(pd.Timestamp(m["hoy"].iloc[0]).date()),
        "pdvs": int(d["saldos"]["pdv"].nunique()),
        "plus": int(d["saldos"]["plu"].nunique()),
        "criticos_inventario": int((saldo["estado_producto"] == "CRITICO").sum()),
        "alertas_total": int(len(al)),
        "alertas_quiebre": int((al["tipo"] == "QUIEBRE").sum()) if not al.empty else 0,
        "alertas_sobrestock": int((al["tipo"] == "SOBRESTOCK").sum()) if not al.empty else 0,
        "prioridad_maxima": int((al["prioridad"] == "MÁXIMA").sum()) if not al.empty else 0,
        "forecast_baja_confianza": int(len(engine.confianza_forecast(m))),
        "top": al.head(5)[["prioridad", "pdv", "plu", "producto", "grupo", "area"]].to_dict("records") if not al.empty else [],
    }


def resumen_texto(d: dict | None = None) -> str:
    k = kpis(d)
    lineas = [
        f"RESUMEN EJECUTIVO — Operación al corte {k['hoy']}",
        f"Cobertura: {k['pdvs']} puntos de venta · {k['plus']} productos.",
        "",
        f"• {k['alertas_quiebre']} alertas de riesgo de quiebre y {k['alertas_sobrestock']} de sobrestock de perecederos.",
        f"• {k['prioridad_maxima']} casos de prioridad MÁXIMA que requieren acción hoy.",
        f"• {k['forecast_baja_confianza']} productos con forecast de baja confianza (decidir con venta real).",
        "",
        "Prioridades del día:",
    ]
    for t in k["top"]:
        lineas.append(f"   - [{t['prioridad']}] {t['producto']} en {t['pdv']} → {t['area']}")
    lineas += [
        "",
        "Acciones sugeridas por área:",
        "   COMPRAS: reponer FRUVER en riesgo de quiebre antes de agotar.",
        "   OPERACIONES: gestionar sobrestock de perecederos para evitar merma.",
        "   INVENTARIOS: revisar inventario improductivo y ajustar conteos.",
    ]
    return "\n".join(lineas)


if __name__ == "__main__":
    print(resumen_texto())
