# Tareas — Copiloto Operativo Mercaldas

Deriva de `plan.md` / `spec.md`. Orden por dependencia. `[P]` = paralelizable.
> Nota: `engine.py` se construye **desde cero**.

---

## Fase 0 — Setup
- [ ] **T1:** Crear `requirements.txt` (pandas, openpyxl, streamlit, requests, python-dotenv). — _Done: `pip install -r requirements.txt` corre sin error en el venv._
- [ ] **T2 [P]:** Crear `.env.example` con `GROQ_API_KEY`, `LLM_PROVIDER=groq`, `LLM_MODEL=llama-3.3-70b-versatile`. — _Done: archivo presente; `.env` real gitignored._
- [ ] **T3 [P]:** `README.md` con cómo correr (motor, copiloto CLI, `streamlit run app.py`). — _Done: pasos reproducibles._

## Fase 1 — Tests primero (TDD) · ref: Criterios de aceptación
- [ ] **T4:** `test_reglas.py` con casos Gherkin: R1 stock<mín (FR-3), R2 FRUVER cobertura<3d (FR-4), R6 sobrestock perecedero URGENTE (FR-8), R12 dato faltante → declara/no inventa (FR-18). — _Done: tests escritos (fallan hasta implementar engine)._
- [ ] **T5 [P]:** Añadir caso R3 prioridad MÁXIMA (FR-5) y R7 improductivo (FR-9) si da tiempo. — _Done: casos añadidos._

## Fase 2 — Motor determinista (`engine.py`) · ref: FR-1…FR-13, NFR-1/2
- [ ] **T6:** Carga de datos + foto vigente de inventario (último snapshot por PDV×PLU). — _Done: `cargar()` y `_saldo_actual()` devuelven shapes esperados (1 fila por PDV×PLU)._ (FR-1/FR-2)
- [ ] **T7:** `metricas()` por PDV×PLU: media diaria 45d (D-1), reciente, venta_bruta_14d, margen_14d, última venta, cobertura, días sin venta, "hoy"=max(saldos) (D-2). — _Done: tabla maestra sin errores; cobertura ∞ si demanda 0._ (NFR-1)
- [ ] **T8:** Reglas de quiebre R1–R4 (`alertas_quiebre`). — _Done: T4 R1/R2 pasan; R3/R4 escalan según comentarios._ (FR-3/6)
- [ ] **T9:** Reglas sobrestock/rotación R5–R7 (`alertas_sobrestock`, `baja_rotacion`). — _Done: T4 R6 pasa; improductivo R7 detecta >15d sin venta y stock>3×mín._ (FR-7/9)
- [ ] **T10:** Confianza forecast R8–R9 (`confianza_forecast`). — _Done: marca wmape>0.70 y FRUVER>0.60 con su advertencia._ (FR-10/11)
- [ ] **T11:** Priorización R10–R11 + evidencia R14 (`construir_alertas`). — _Done: alertas ordenadas por R10; >10 mismo tipo → top 5 por venta_bruta_14d; cada fila trae `evidencia`._ (FR-12/13/19)
- [ ] **T12:** Correr `engine.py` y validar conteos contra `estado_producto` del Excel + revisar 2-3 alertas a mano. — _Done: cifras coherentes; T4/T5 verdes._

## Fase 3 — Copiloto + LLM · ref: FR-14…FR-21, NFR-4/5
- [ ] **T13:** `llm.py` cliente provider-agnóstico (Groq OpenAI-compatible) + carga key + manejo de error. — _Done: `chat(system,user)` responde con key; lanza/atrapa excepción sin red._ (NFR-4)
- [ ] **T14:** `copiloto.py` — mapear 6 preguntas → funciones del motor; el LLM solo redacta (R13), cita evidencia, NO calcula. — _Done: las 6 preguntas devuelven texto + tabla + evidencia._ (FR-14/15/19)
- [ ] **T15:** Enrutar por área (R15) y escalar si falta dato (R16); **fallback plantilla** si LLM caído (NFR-5). — _Done: con LLM apagado responde por plantilla; pregunta sin datos → "escalar a humano"._ (FR-16/20)
- [ ] **T16 [P]:** `resumen_ejecutivo.py` — KPIs (nº críticos, sobrestock, top prioridades) + acciones, en lenguaje de negocio. — _Done: genera resumen de ≤1 página._ (FR-17)

## Fase 4 — Conectores (simulados) · ref: §8 plan, fuera de alcance real
- [ ] **T17 [P]:** `connectors.py` stubs: `from_sql_server()`, `to_powerbi()`, `notify_teams()`, `send_email()` (documentados, retornan mock). — _Done: importan y "simulan" envío con log._

## Fase 5 — UI (`app.py`, Streamlit) · ref: FR-22, R17
- [ ] **T18:** UI: chat de 6 preguntas + tablas de alertas priorizadas + resumen ejecutivo. — _Done: `streamlit run app.py` levanta y responde las 6._ (FR-22)
- [ ] **T19:** Mostrar SIEMPRE evidencia; **ocultar proveedor/precio/margen** en vista pública (toggle interno). — _Done: vista pública sin campos confidenciales._ (R17/FR-21)

## Fase 6 — Entregables (docs)
- [ ] **T20 [P]:** `entregables/01_diagnostico.md` (usuarios, proceso, decisiones, riesgos si la IA se equivoca). — _Done: cubre los 3 puntos del entregable 01._
- [ ] **T21 [P]:** `entregables/02_arquitectura.md` (diagrama datos→reglas→agente→interfaz, conectores SQL Server/Power BI/Teams/correo, control de errores). — _Done: cubre entregable 02._
- [ ] **T22 [P]:** `entregables/04_presentacion.md` (guion 10 min: problema, solución, demo, impacto, riesgos, próximos pasos; menciona **Spec-Driven** specify→plan→tasks→implement). — _Done: guion cronometrable._

## Fase 7 — Verificación y export
- [ ] **T23:** Correr toda la suite (`pytest`) + humo de la UI con las 6 preguntas. — _Done: tests verdes; demo fluida._
- [ ] **T24:** Export: docs `.md` → `.docx` y guion → `.pptx`. — _Done: archivos en `entregables/` listos para entregar._
- [ ] **T25:** Repaso final + ensayo de la presentación (10 min). — _Done: pitch claro de qué es IA y qué es determinista._

---

### Trazabilidad rápida
- Quiebre R1–R4 → T8 (tests T4). Sobrestock/rotación R5–R7 → T9. Forecast R8–R9 → T10.
  Priorización R10–R11 → T11. Copiloto/LLM R12–R17 → T13–T16, T19. UI → T18–T19.

**Siguiente paso:** `/tests-first` (afinar y escribir las pruebas antes de implementar) o, si prefieres avanzar directo por el tiempo, `/implement` empezando por la Fase 0 y 1.
