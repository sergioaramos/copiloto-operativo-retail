# 02 · Arquitectura de la solución
### Copiloto Operativo Mercaldas

> Construida con **Spec-Driven**: la arquitectura sale directo del `plan.md` (incluye 2 mini-ADRs
> con sus trade-offs). Stack 100% open-source y costo de operación bajo.

---

## 1. Principio de diseño (el corazón)
**El motor calcula (determinista), el LLM traduce (lenguaje de negocio), la evidencia respalda.**
La IA **nunca** produce un número; solo redacta sobre datos ya calculados.

## 2. Arquitectura del prototipo (lo que está corriendo)
```
   FUENTES (Excel/CSV)            CAPA DETERMINISTA (Pandas) · engine.py
 ┌───────────────────┐         ┌────────────────────────────────────────┐
 │ ventas (45 días)  │         │ 1. carga + foto vigente de inventario   │
 │ saldos (snapshot) │ ──────► │ 2. métricas por PDV×PLU (cobertura,     │
 │ forecast (7/30d)  │         │    rotación, días sin venta)            │
 │ comentarios       │         │ 3. reglas R1–R11 → alertas + prioridad  │
 │ reglas (R1–R17)   │         │ 4. EVIDENCIA por alerta (R14)           │
 └───────────────────┘         └──────────────────┬─────────────────────┘
                                                   │ tablas + evidencia
                               ┌───────────────────▼─────────────────────┐
                               │ COPILOTO · copiloto.py + llm.py          │
                               │ • 6 preguntas → funciones del motor      │
                               │ • LLM (Groq Llama 3.3) TRADUCE (R13)     │
                               │ • enruta por área (R15)                  │
                               │ • escala a humano si falta dato (R16)    │
                               │ • fallback a plantilla si LLM cae (NFR-5)│
                               └───────────────────┬─────────────────────┘
                                                   │
                               ┌───────────────────▼─────────────────────┐
                               │ INTERFAZ · app.py (Streamlit)            │
                               │ chat 6 preguntas · alertas · resumen     │
                               │ evidencia visible · oculta confid. (R17) │
                               └──────────────────────────────────────────┘
```

## 3. Flujo de una pregunta (ReAct simplificado y controlado)
```
Usuario: "¿Qué se me va a agotar esta semana?"
  1. Enrutamiento DETERMINISTA  → identifica la pregunta (P1)
  2. Cálculo DETERMINISTA       → engine.construir_alertas() filtra QUIEBRE + evidencia
  3. Traducción (LLM)           → redacta en lenguaje de negocio SOLO con esos datos
  4. Respuesta                  → texto + tabla + evidencia + fuente
```
**Decisión clave (criterio de IA):** el enrutamiento y el cálculo **no** los decide el LLM. Las
funciones del motor son, conceptualmente, las "herramientas"; si se quisiera un agente ReAct con
function-calling, esas mismas funciones serían las tools. Aquí se priorizó **control y determinismo**.

## 4. Herramientas, APIs e integraciones
| Componente | Tecnología | Rol |
|---|---|---|
| Motor de reglas | **Python + Pandas** | Cálculo determinista (R1–R11) |
| LLM | **Groq · Llama 3.3 70B** (API OpenAI-compatible) | Traducción a negocio (R13). **Provider-agnóstico** |
| Interfaz | **Streamlit** | UI web demoable |
| Validación | **pytest** | 6 pruebas TDD sobre las reglas |
| Config/secretos | **.env** (python-dotenv) | `GROQ_API_KEY` fuera del código |

## 5. Integración a producción (diseño — se simula con `connectors.py`)
```
        ┌──────────────┐   read_sql    ┌───────────────────────┐   push    ┌────────────┐
        │  SQL Server  │ ────────────► │  MOTOR (Pandas)       │ ────────► │  Power BI  │
        │ (VTEX/ERP/POS)│              │  reglas R1–R11        │           │ (dashboards)│
        └──────────────┘               └─────────┬─────────────┘           └────────────┘
                                                  │ alertas priorizadas (R15)
                                  ┌───────────────┼───────────────┐
                                  ▼               ▼               ▼
                            ┌──────────┐    ┌──────────┐    ┌──────────┐
                            │  Teams   │    │  Correo  │    │ Copiloto │
                            │ (Compras)│    │(Gerencia)│    │   (web)  │
                            └──────────┘    └──────────┘    └──────────┘
            Programación: un cron/Airflow corre el motor cada mañana y empuja las alertas.
```
- **SQL Server** reemplaza el Excel como origen (`pandas.read_sql`).
- **Power BI** consume las tablas de alertas (dataset push).
- **Teams / correo** reciben alertas por área (R15) y el resumen ejecutivo.
- Los stubs `from_sql_server() · to_powerbi() · notify_teams() · send_email()` documentan el contrato.

## 6. Control de errores y casos límite
| Caso | Manejo |
|---|---|
| Demanda 0 (división por cero) | `dias_cobertura = ∞` → no dispara R2 |
| PLU sin forecast/ventas | métricas en `NaN`; la regla no dispara; el copiloto **declara el dato faltante** (R12) |
| Sin comentarios recientes | R3/R4 simplemente no escalan (no es error) |
| LLM caído / sin red | **fallback a plantilla** determinista (NFR-5) |
| Datos decorativos del Excel | parseo con encabezado correcto / CSV limpios |

## 7. Seguridad, confidencialidad y monitoreo
- **Confidencialidad (R17):** proveedor, precio y margen ocultos en vista pública (toggle interno).
- **Secretos:** API key en `.env`, nunca en código.
- **Trazabilidad (NFR-2):** toda alerta es auditable hasta la fila de origen (evidencia).
- **Monitoreo (producción):** log de cada corrida, nº de alertas por área, tasa de uso del LLM vs
  plantilla, y latencia. Alertas de salud si el motor o el origen de datos fallan.

## 8. Mini-ADRs (decisiones con trade-off)
- **ADR-1 · Determinista vs LLM:** todo cálculo en Pandas; el LLM solo redacta. *Beneficio:*
  consistencia y cero alucinación en cifras. *Costo:* el LLM no "razona números" (no lo necesita).
- **ADR-2 · Streamlit vs Next.js:** UI en Streamlit por velocidad sobre el motor Python. *Costo:*
  no espeja un stack web productivo (Next.js) — se plantea como evolución.
