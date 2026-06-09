"""
Cliente LLM provider-agnóstico (Groq por defecto, API OpenAI-compatible).
El LLM SOLO traduce a lenguaje de negocio; NUNCA calcula cifras (R12/R13).
Si no hay key o falla la red → se lanza excepción y el copiloto cae a plantilla (NFR-5).
"""
from __future__ import annotations
import os
import requests

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
except Exception:
    pass

PROVIDER = os.environ.get("LLM_PROVIDER", "groq")
MODEL = os.environ.get("LLM_MODEL", "llama-3.3-70b-versatile")
_ENDPOINTS = {"groq": "https://api.groq.com/openai/v1/chat/completions"}
_KEYS = {"groq": "GROQ_API_KEY"}


def disponible() -> bool:
    return bool(os.environ.get(_KEYS.get(PROVIDER, ""), ""))


def chat(system: str, user: str, temperature: float = 0.2, timeout: int = 20) -> str:
    """Devuelve el texto del LLM. Lanza excepción si no hay key / falla la red."""
    key = os.environ.get(_KEYS.get(PROVIDER, ""), "")
    if not key:
        raise RuntimeError("Sin API key de LLM")
    resp = requests.post(
        _ENDPOINTS[PROVIDER],
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": MODEL,
            "temperature": temperature,  # baja → preciso, consistente (datos)
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
        },
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()
