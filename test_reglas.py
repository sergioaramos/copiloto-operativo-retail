"""
Pruebas del MOTOR DETERMINISTA (TDD — escritas antes de engine.py).
Datos sintéticos pequeños por test (no dependen del Excel real).
Cada test indica el criterio de aceptación / FR que cubre.

Ejecutar:  python -m pytest test_reglas.py -q
"""
import pandas as pd
import pytest

import engine  # noqa: F401  (aún no existe → rojo; TDD)

HOY = pd.Timestamp("2026-05-30")


# ----------------------------- helpers -----------------------------
def _ventas(rows):
    cols = ["fecha", "pdv", "plu", "producto", "grupo", "venta_unidades", "venta_bruta", "margen_cop"]
    return pd.DataFrame(rows, columns=cols)


def _saldos(rows):
    cols = ["fecha", "pdv", "plu", "producto", "grupo", "stock_actual", "stock_minimo",
            "estado_producto", "proveedor", "dias_sin_reposicion"]
    return pd.DataFrame(rows, columns=cols)


def _forecast(rows):
    cols = ["fecha_corte", "pdv", "plu", "producto", "grupo",
            "demanda_forecast_7d", "demanda_forecast_30d", "wmape_modelo", "confianza"]
    return pd.DataFrame(rows, columns=cols)


def _comentarios(rows):
    cols = ["fecha", "hora", "pdv", "nombre_pdv", "plu", "producto", "usuario",
            "comentario", "categoria_comentario"]
    return pd.DataFrame(rows, columns=cols)


def _ventas_diarias(pdv, plu, prod, grupo, ud, dias=30):
    """Genera 'dias' filas de venta (una por día) para que metricas() tenga base."""
    return [[HOY - pd.Timedelta(days=i), pdv, plu, prod, grupo, ud, ud * 100, ud * 20]
            for i in range(dias)]


def _d(ventas, saldos, forecast, comentarios=None):
    return {
        "ventas": _ventas(ventas),
        "saldos": _saldos(saldos),
        "forecast": _forecast(forecast),
        "comentarios": _comentarios(comentarios or []),
    }


# ----------------------------- R1 (FR-3) -----------------------------
def test_r1_quiebre_stock_bajo_minimo_aparece_y_cita_evidencia():
    # cubre AC "Riesgo de quiebre por PDV" / FR-3
    d = _d(
        ventas=_ventas_diarias("PDV-01", 1000, "Tomate", "FRUVER", 5)
        + _ventas_diarias("PDV-01", 2000, "Arroz", "ABARROTES", 5),
        saldos=[
            [HOY, "PDV-01", 1000, "Tomate", "FRUVER", 2, 5, "CRITICO", "ProvA", 6],   # 2 < 5 → quiebre
            [HOY, "PDV-01", 2000, "Arroz", "ABARROTES", 50, 5, "NORMAL", "ProvB", 1],  # 50 >= 5 → no
        ],
        forecast=[
            [HOY, "PDV-01", 1000, "Tomate", "FRUVER", 35, 150, 0.2, "ALTA"],
            [HOY, "PDV-01", 2000, "Arroz", "ABARROTES", 35, 150, 0.2, "ALTA"],
        ],
    )
    m = engine.metricas(d)
    q = engine.alertas_quiebre(m, d)
    plus = set(q["plu"].astype(int))
    assert 1000 in plus           # stock bajo el mínimo → alerta
    assert 2000 not in plus       # stock suficiente → NO alerta
    fila = q[q["plu"].astype(int) == 1000].iloc[0]
    assert "2" in str(fila["evidencia"]) and "5" in str(fila["evidencia"])  # cita stock y mínimo (R14)


# ----------------------------- R2 (FR-4) -----------------------------
def test_r2_fruver_cobertura_menor_3_dias_es_critico():
    # cubre AC "FRUVER crítico por cobertura" / FR-4
    # stock 10, forecast_7d=70 → demanda diaria 10 → cobertura 1 día (<3)
    d = _d(
        ventas=_ventas_diarias("PDV-01", 1000, "Tomate", "FRUVER", 10),
        saldos=[[HOY, "PDV-01", 1000, "Tomate", "FRUVER", 10, 5, "NORMAL", "ProvA", 2]],
        forecast=[[HOY, "PDV-01", 1000, "Tomate", "FRUVER", 70, 300, 0.2, "ALTA"]],
    )
    m = engine.metricas(d)
    q = engine.alertas_quiebre(m, d)
    fila = q[q["plu"].astype(int) == 1000]
    assert not fila.empty
    assert fila.iloc[0]["nivel"] == "CRITICO"


# ----------------------------- R6 (FR-8) -----------------------------
def test_r6_sobrestock_perecedero_es_urgente_y_operaciones():
    # cubre AC "Sobrestock perecedero urgente" / FR-8
    d = _d(
        ventas=_ventas_diarias("PDV-02", 1010, "Pechuga", "CARNES", 3),
        saldos=[[HOY, "PDV-02", 1010, "Pechuga", "CARNES", 200, 10, "SOBRESTOCK", "ProvC", 1]],
        forecast=[[HOY, "PDV-02", 1010, "Pechuga", "CARNES", 21, 90, 0.3, "MEDIA"]],
    )
    m = engine.metricas(d)
    s = engine.alertas_sobrestock(m, d)
    fila = s[(s["plu"].astype(int) == 1010) & (s["tipo"] == "SOBRESTOCK")]
    assert not fila.empty
    assert fila.iloc[0]["prioridad"] == "URGENTE"
    assert fila.iloc[0]["area"] == "OPERACIONES"


# ----------------------------- R12 / R16 (FR-18 / FR-20) -----------------------------
def test_r12_dato_faltante_no_inventa_ni_falla():
    # cubre AC "No inventar datos" / FR-18, FR-20
    # PLU sin fila de forecast → no debe romper ni inventar cobertura
    d = _d(
        ventas=_ventas_diarias("PDV-03", 3000, "Jabón", "ASEO", 4),
        saldos=[[HOY, "PDV-03", 3000, "Jabón", "ASEO", 40, 5, "NORMAL", "ProvD", 3]],
        forecast=[],  # sin forecast
    )
    m = engine.metricas(d)  # no debe lanzar excepción
    fila = m[m["plu"].astype(int) == 3000].iloc[0]
    # cobertura no inventada: infinita o nula (no un número arbitrario)
    cob = fila["dias_cobertura"]
    assert cob != cob or cob == float("inf") or pd.isna(cob)  # NaN o inf, nunca un valor falso
    q = engine.alertas_quiebre(m, d)
    # stock 40 >= min 5 y sin forecast → R2 no dispara
    assert 3000 not in set(q["plu"].astype(int)) if not q.empty else True


# ----------------------------- R3 (FR-5) -----------------------------
def test_r3_critico_con_comentario_alerta_stock_es_prioridad_maxima():
    # cubre AC "Prioridad máxima por comentario operativo" / FR-5
    d = _d(
        ventas=_ventas_diarias("PDV-01", 1000, "Tomate", "FRUVER", 5),
        saldos=[[HOY, "PDV-01", 1000, "Tomate", "FRUVER", 2, 5, "CRITICO", "ProvA", 6]],
        forecast=[[HOY, "PDV-01", 1000, "Tomate", "FRUVER", 35, 150, 0.2, "ALTA"]],
        comentarios=[[HOY - pd.Timedelta(days=1), "08:00", "PDV-01", "Centro", 1000, "Tomate",
                      "Admin.Punto", "Se está agotando el tomate", "ALERTA_STOCK"]],
    )
    m = engine.metricas(d)
    q = engine.alertas_quiebre(m, d)
    fila = q[q["plu"].astype(int) == 1000].iloc[0]
    assert fila["prioridad"] == "MÁXIMA"


# ----------------------------- NFR-1 determinismo -----------------------------
def test_determinismo_misma_entrada_misma_salida():
    # cubre NFR-1
    d = _d(
        ventas=_ventas_diarias("PDV-01", 1000, "Tomate", "FRUVER", 5),
        saldos=[[HOY, "PDV-01", 1000, "Tomate", "FRUVER", 2, 5, "CRITICO", "ProvA", 6]],
        forecast=[[HOY, "PDV-01", 1000, "Tomate", "FRUVER", 35, 150, 0.2, "ALTA"]],
    )
    a1 = engine.construir_alertas(d)
    a2 = engine.construir_alertas(d)
    pd.testing.assert_frame_equal(a1.reset_index(drop=True), a2.reset_index(drop=True))
