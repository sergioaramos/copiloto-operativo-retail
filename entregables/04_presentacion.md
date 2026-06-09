# 04 · Presentación ejecutiva (10 min)
### Copiloto Operativo Mercaldas · Audiencia: Datos, RRHH y Negocio

> Guion slide por slide con tiempos y notas del orador. Termina en una demo en vivo.

---

## Slide 1 — Portada (0:30)
**Copiloto Operativo Mercaldas — decisiones de comercial e inventario.**
Sergio Ramos · Desarrollador de Agentes de IA · 2026.
> *"Voy a mostrar un copiloto que convierte horas de revisión manual en una respuesta de segundos,
> sin inventar datos. Lo construí con metodología Spec-Driven."*

## Slide 2 — El problema (1:00)
- Decisiones manuales y lentas; datos dispersos (BD, Excel, correos, Power BI).
- Alertas de quiebre/sobrestock **tarde** → venta perdida + merma.
- Falta traducción a lenguaje de gerencia.
> *"Hoy revisar 5 tiendas × 37 productos toma horas; y cuando llega la alerta, el daño ya está hecho."*

## Slide 3 — La solución en una frase (0:45)
**El motor calcula · el LLM traduce · la evidencia respalda.**
- Cálculos críticos: **deterministas** (Pandas, 17 reglas de negocio).
- IA: **solo** traduce a lenguaje de negocio y enruta por área.
> *"En decisiones que mueven plata, la IA nunca es la fuente del número."*

## Slide 4 — Arquitectura (1:30)
*(Diagrama de 3 capas: Fuentes → Motor Pandas → Copiloto LLM → UI; + conectores a producción.)*
- Motor (Pandas) · LLM (Groq Llama 3.3, intercambiable) · UI (Streamlit).
- Producción: SQL Server (origen) → motor → Power BI / Teams / correo.
> *"Hoy lee un Excel; en producción lee SQL Server y empuja alertas a Teams por área."*

## Slide 5 — Criterio de IA: qué calcula la regla y qué el LLM (1:30)
| Determinista (Pandas, R1–R11) | LLM (R13/R15) | Gobernanza (R12/R14/R16/R17) |
|---|---|---|
| quiebre, sobrestock, rotación, priorización | redacta a negocio, enruta por área | no inventa, cita evidencia, escala, confidencialidad |
> *"Este es el punto clave: separé con criterio lo que debe ser exacto de lo que debe ser legible."*

## Slide 6 — Demo en vivo (3:00)
1. **Alertas:** 67 priorizadas (R10); filtro por área = Compras.
2. **Copiloto P1:** "¿qué se agota esta semana?" → texto + tabla + **evidencia** (R14).
3. **Resiliencia:** apago la IA → responde igual por plantilla (NFR-5).
4. **Confidencialidad:** toggle "Vista interna" → aparece/desaparece proveedor y margen (R17).
> *"Fíjense: el texto lo redacta la IA, pero cada cifra trae su evidencia y sale del motor."*

## Slide 7 — Impacto y métricas de valor (1:00)
- De **horas → segundos** en revisión de inventario.
- **Menos venta perdida** (anticipa quiebre) y **menos merma** (sobrestock perecedero).
- Hoy: **67 alertas** priorizadas, **59** con forecast de baja confianza señalados.
- Indicadores a medir: % quiebres evitados, merma reducida, tiempo de análisis, adopción.

## Slide 8 — Riesgos y cómo los controlo (1:00)
- Alucinación → cálculo determinista (R12). Sin sustento → evidencia (R14).
- Forecast malo → advertencia (R8/R9). IA caída → plantilla (NFR-5).
- Datos sensibles → ocultos (R17). Falta de info → escala a humano (R16).

## Slide 9 — Metodología: Spec-Driven Development (0:45)
**specify → plan → tasks → tests (TDD) → implement.**
- Documenté QUÉ/PORQUÉ y CÓMO antes de codear; pruebas antes que código.
- Resultado: trazable (cada línea mapea a un requisito), mantenible, explicable.
> *"No es vibe coding: es diseño riguroso; por eso puedo defender cada pieza."*

## Slide 10 — Próximos pasos (0:30)
- Conectar SQL Server real + push a Teams/Power BI.
- Sugerencia de cantidad de reposición (con aviso de confianza).
- Lector de comentarios (NLP) y memoria de conversación.
- Evolución a **agente multi-herramienta** (ReAct) y multi-área.

## Cierre (0:15)
> *"Un copiloto que decide con reglas, comunica con IA y nunca inventa. Construido con criterio
> y método. Gracias — quedo atento a sus preguntas."*

---

### Anexo · Preguntas probables y respuestas
- **¿La IA inventa los números?** No: los calcula Pandas; el LLM solo redacta. Auditable.
- **¿Por qué Groq/Llama y no GPT-4?** Costo bajo + suficiente; y es intercambiable (1 variable).
- **¿Es un agente con function-calling?** Hoy enrutamiento determinista; las funciones del motor
  serían las tools si lo vuelvo ReAct. Prioricé control para datos críticos.
- **¿Por qué "0 prioridad máxima"?** R3 exige comentario ALERTA_STOCK ≤3 días; los del dataset son
  de hace 5 → la regla está, no dispara. (Demuestra que entiendo la regla y no invento.)
