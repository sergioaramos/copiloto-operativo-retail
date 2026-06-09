# Plan técnico — Copiloto Operativo Mercaldas

Deriva de `spec.md` (FR-1…FR-22, NFR-1…NFR-6, D-1…D-3). Paso 2 de Spec-Driven (el CÓMO).

---

## 1. Stack y decisiones técnicas

| Decisión | Elección | Por qué / trade-off |
|---|---|---|
| Lenguaje del motor | **Python + Pandas** | La prueba evalúa Pandas; cálculo tabular determinista y auditable. |
| Cálculos críticos | **100% determinista en Pandas** (R1–R11) | El LLM no calcula → consistencia (NFR-1) y cero alucinación en cifras (R12). |
| LLM | **Groq · Llama 3.3 70B**, API OpenAI-compatible | Gratis + tool/chat; **provider-agnóstico** (NFR-4): cambiar proveedor = 1 variable. |
| Rol del LLM | **Solo traducir a negocio (R13) + enrutar (R15)** | Separa "motor de verdad" de "narrador". |
| Resiliencia | **Fallback a plantilla** si no hay red/LLM | Degradación elegante (NFR-5): la demo nunca se cae. |
| UI | **Streamlit** | Web demoable en minutos montada sobre el motor; mismo lenguaje, sin plomería de API. |
| Conectores externos | **Stubs simulados** (SQL Server/Power BI/Teams/correo) | Fuera de alcance desplegar; se **diseña** la integración. |
| Entrega docs | **Markdown → .docx/.pptx** | Rápido de escribir; export profesional al final. |

### Mini-ADR 1 — Determinista vs LLM
**Contexto:** la rúbrica pesa 20% el "criterio de IA". **Decisión:** toda alerta (quiebre,
sobrestock, rotación, priorización) se calcula con reglas en Pandas; el LLM solo redacta.
**Consecuencia:** trazabilidad total (NFR-2) y la frase de venta "los números no los inventa el
modelo". Costo: el LLM no puede "razonar números", pero no lo necesita.

### Mini-ADR 2 — Streamlit sobre Next.js
**Contexto:** queda tiempo pero la UI no debe poner en riesgo el core. **Decisión:** Streamlit
en Python, reusa `engine.py` y `copiloto.py` por import directo. **Consecuencia:** UI web en
~30-40 min, sin exponer API. Costo: no espeja el stack Next.js de FinanzasSR (se menciona como
evolución natural a producción).

---

## 2. Arquitectura

```
                         ┌────────────────────────────────────────────┐
   FUENTES (Excel)       │  CAPA DETERMINISTA (Pandas) — engine.py     │
   ventas, saldos,  ───► │  • carga + foto de inventario vigente       │
   forecast,             │  • métricas por PDV×PLU                      │
   comentarios,          │  • reglas R1–R11 → alertas + priorización   │
   reglas_negocio        │  • cada alerta lleva EVIDENCIA (R14)         │
                         └───────────────┬─────────────────────────────┘
                                         │ (datos/figuras, JSON/DataFrame)
                         ┌───────────────▼─────────────────────────────┐
                         │  COPILOTO — copiloto.py                      │
                         │  • mapea las 6 preguntas → funciones motor   │
                         │  • LLM (Groq) TRADUCE a negocio (R13)        │
                         │  • enruta por área COMPRAS/INV/OPER (R15)    │
                         │  • si no hay dato → escala a humano (R16)    │
                         │  • fallback plantilla si LLM caído (NFR-5)   │
                         └───────────────┬─────────────────────────────┘
                                         │
                         ┌───────────────▼─────────────────────────────┐
                         │  INTERFAZ — app.py (Streamlit)               │
                         │  • chat de 6 preguntas + tablas + resumen    │
                         │  • muestra SIEMPRE la evidencia              │
                         │  • oculta proveedor/precio/margen (R17)      │
                         └───────────────┬─────────────────────────────┘
                                         │ (visión a producción — stubs)
          ┌──────────────┬──────────────┼───────────────┬──────────────┐
          ▼              ▼              ▼               ▼              ▼
     SQL Server     Power BI         Teams           Correo        (cron/alertas)
   (origen datos) (dashboards)   (alertas push)   (resúmenes)   connectors.py (simulado)
```

**Flujo de una pregunta:** UI → `copiloto.responder(pregunta)` → llama función determinista del
motor → obtiene tabla + evidencia → LLM la redacta en lenguaje de negocio → UI muestra texto +
tabla + evidencia. Ningún número pasa por "criterio" del LLM.

---

## 3. Modelo de datos (en memoria, sin BD)
No hay migraciones. Tabla maestra por **PDV × PLU** construida en `engine.metricas()`:
`stock_actual, stock_minimo, estado_producto, proveedor, dias_sin_reposicion,
venta_diaria_hist (D-1), venta_diaria_reciente, venta_bruta_14d, margen_14d, ultima_venta,
demanda_forecast_7d/30d, wmape_modelo, confianza, demanda_diaria_fc, dias_cobertura,
dias_sin_venta, hoy (D-2)`. Salida de alertas: `tipo, prioridad, nivel, pdv, plu, producto,
grupo, area, reglas, evidencia, venta_bruta_14d, margen_14d`.

---

## 4. Cambios por archivo (alto nivel)

| Archivo | Rol | Estado |
|---|---|---|
| `engine.py` | Motor determinista (R1–R11), priorización, evidencia | Borrador → alinear a FR + edge cases |
| `copiloto.py` | Mapea 6 preguntas → motor; narra con Groq; fallback plantilla; enruta área | Nuevo |
| `llm.py` | Cliente LLM provider-agnóstico (Groq OpenAI-compatible) + carga de key | Nuevo |
| `resumen_ejecutivo.py` | Genera resumen para gerencia (texto + KPIs) | Nuevo (o función en copiloto) |
| `connectors.py` | Stubs: `from_sql_server()`, `to_powerbi()`, `notify_teams()`, `send_email()` | Nuevo (simulado) |
| `app.py` | UI Streamlit (chat + tablas + resumen + evidencia) | Nuevo |
| `requirements.txt` | pandas, openpyxl, streamlit, requests, python-dotenv | Nuevo |
| `.env.example` | `GROQ_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL` | Nuevo |
| `README.md` | Cómo correr (motor, copiloto CLI, `streamlit run app.py`) | Nuevo |
| `entregables/01_diagnostico.md` | Entregable 1 | Nuevo |
| `entregables/02_arquitectura.md` | Entregable 2 (este diagrama + conectores + control de errores) | Nuevo |
| `entregables/04_presentacion.md` | Guion 10 min (incluye Spec-Driven) | Nuevo |

---

## 5. Control de errores / edge cases
- **División por cero** en cobertura (demanda 0) → `dias_cobertura = ∞` (no alerta por R2). ✔ ya previsto.
- **PLU sin forecast / sin ventas** → métricas con `NaN`/`0`; la regla que dependa del dato no
  dispara y, si se pregunta, el copiloto **declara dato faltante** (R12/R16).
- **Sin comentarios recientes** → R3/R4 simplemente no escalan (no error).
- **LLM caído / sin red** → `copiloto` detecta excepción y usa **plantilla determinista** (NFR-5).
- **Confidencialidad** → la vista pública de la UI oculta `proveedor/precio/margen`; visibles solo
  en vista "interna" (R17).
- **Datos decorativos del Excel** → ya resuelto leyendo con header en la fila correcta / CSV limpios.

---

## 6. Riesgos y mitigaciones
| Riesgo | Mitigación |
|---|---|
| LLM inventa cifras | No se le pide calcular; se le pasan datos ya calculados y se le instruye citar evidencia. |
| Red/API falla en la demo | Fallback a plantilla; la UI sigue mostrando alertas y tablas. |
| Sobre-ingeniería por tiempo | Orden: motor → copiloto → resumen → UI; cada uno es entregable por sí solo. |
| Interpretación errónea de una regla | Cada regla referencia su Rn en el código y en la evidencia (auditable). |

## 7. Estrategia de pruebas
- **Sanidad del motor:** correr `engine.py` y verificar conteos (críticos, sobrestock, etc.) contra
  los `estado_producto` del Excel; revisar 2-3 alertas a mano contra la fila fuente.
- **Casos Gherkin de la spec:** un mini `test_reglas.py` que valide R1 (stock<mín), R2 (FRUVER<3d),
  R6 (sobrestock perecedero), R12 (no inventar → dato faltante declara).
- **Copiloto:** las 6 preguntas devuelven respuesta + evidencia; con LLM apagado, plantilla responde.
- **UI:** humo manual (`streamlit run app.py`): hacer las 6 preguntas y ver tablas + evidencia.

## 8. Impacto / integración a producción (diseño, no se despliega)
- **SQL Server** como origen real (reemplaza CSV) vía `read_sql`.
- **Power BI** consumiría las tablas de alertas (dataset/push).
- **Teams/correo** recibirían las alertas priorizadas (R15) por área.
- **Programación** (cron/Airflow) para correr el motor cada mañana y empujar alertas.

---

**Siguiente paso:** `/tasks` — descomponer este plan en tareas pequeñas y verificables.
