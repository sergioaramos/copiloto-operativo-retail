"""
Conectores a sistemas de Mercaldas — STUBS SIMULADOS (visión a producción).
NO despliegan nada: documentan cómo se integraría y registran la acción (log).
En producción reemplazan los CSV por el origen real y empujan las alertas.
"""
from __future__ import annotations
import pandas as pd


def from_sql_server(query: str) -> pd.DataFrame:
    """PROD: pd.read_sql(query, engine_sqlalchemy). Aquí: simulado."""
    print(f"[SQL Server] (simulado) ejecutaría: {query}")
    return pd.DataFrame()


def to_powerbi(df: pd.DataFrame, dataset: str = "alertas_operativas") -> bool:
    """PROD: push al dataset de Power BI vía API REST. Aquí: simulado."""
    print(f"[Power BI] (simulado) publicaría {len(df)} filas en dataset '{dataset}'")
    return True


def notify_teams(alertas: pd.DataFrame, area: str) -> bool:
    """PROD: webhook de Teams del canal del área. Aquí: simulado."""
    n = 0 if alertas is None or alertas.empty else len(alertas)
    print(f"[Teams] (simulado) enviaría {n} alertas al canal de {area}")
    return True


def send_email(asunto: str, cuerpo: str, para: str) -> bool:
    """PROD: SMTP corporativo / Graph API. Aquí: simulado."""
    print(f"[Correo] (simulado) → {para} · asunto: {asunto} · {len(cuerpo)} chars")
    return True
