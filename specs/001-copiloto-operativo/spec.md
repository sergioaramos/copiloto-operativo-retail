# Spec — Copiloto Operativo Mercaldas

- **Feature:** Copiloto Operativo para decisiones comerciales e inventario
- **Contexto:** Prueba técnica · Desarrollador de Agentes de IA · Mercaldas (Manizales) · 2026
- **Metodología:** Spec-Driven Development (Paso 1 — el QUÉ y el PORQUÉ)
- **Issue/Work item:** N/A (prueba técnica)

---

## Resumen
Copiloto de IA que responde preguntas operativas de comercial e inventario (quiebre,
sobrestock, rotación, priorización) calculando **siempre con reglas deterministas** sobre
los datos entregados, y usando un LLM **solo** para traducir esas conclusiones a lenguaje de
negocio. Cada recomendación cita el dato que la respalda y el sistema nunca inventa.

## Objetivo y por qué
Hoy comercial/compras/inventarios deciden de forma **manual y lenta**, con datos **dispersos**
(BD, Excel, correos, Power BI) y **alertas tardías** de quiebre/sobrestock. Falta además una
**traducción** de los datos técnicos al lenguaje de gerencia. El copiloto reduce el tiempo de
análisis semanal de horas a minutos, **anticipa** alertas y **comunica** en lenguaje de negocio,
sin exponer datos confidenciales ni arriesgar decisiones con cifras inventadas.

## Usuarios / actores
- **Compras:** decide reposiciones y negociación con proveedores.
- **Inventarios:** ajustes de stock, conteos físicos, control de improductivo.
- **Operaciones (administradores de PDV):** exhibición, calidad, merma, rotación física.
- **Gerencia comercial:** necesita el "qué y por qué" en lenguaje de negocio.
- **Sistema/Agente:** ejecuta el análisis y enruta alertas; escala a humano cuando no hay certeza.

## Requisitos funcionales (EARS)

### Ingesta de datos
- **FR-1.** El sistema DEBE cargar las cinco fuentes entregadas (ventas, saldos, forecast,
  comentarios, reglas de negocio) por PDV × PLU.
- **FR-2.** MIENTRAS exista más de una foto de inventario por PDV × PLU, el sistema DEBE usar
  el snapshot **más reciente** como stock vigente.

### Motor determinista — Quiebre (R1–R4)
- **FR-3.** SI `stock_actual < stock_minimo`, ENTONCES el sistema DEBE marcar el producto en
  **riesgo de quiebre** (R1).
- **FR-4.** SI el grupo es FRUVER Y la cobertura proyectada (`stock_actual ÷ (forecast_7d/7)`)
  es menor a 3 días, ENTONCES el sistema DEBE marcarlo en **riesgo crítico** (R2).
- **FR-5.** CUANDO un producto en estado CRITICO o BAJO tenga comentarios de categoría
  `ALERTA_STOCK` en los últimos 3 días, el sistema DEBE elevar su prioridad a **MÁXIMA** (R3).
- **FR-6.** SI el proveedor habitual del producto tiene reporte de "no entrega"/"problema
  logístico" en comentarios, ENTONCES el sistema DEBE **escalar un nivel** el riesgo (R4).

### Motor determinista — Sobrestock y rotación (R5–R7)
- **FR-7.** SI un producto lleva >20 días con venta diaria promedio menor al 20% de su media
  histórica en ese PDV, ENTONCES el sistema DEBE clasificarlo como **baja rotación** (R5).
- **FR-8.** SI un producto está en estado SOBRESTOCK Y su grupo es FRUVER o CARNES, ENTONCES el
  sistema DEBE marcarlo **URGENTE** por riesgo de merma (R6).
- **FR-9.** SI un producto lleva >15 días sin venta en ese PDV Y su `stock_actual` supera el
  triple del `stock_minimo`, ENTONCES el sistema DEBE clasificarlo **inventario improductivo** (R7).

### Motor determinista — Confianza del forecast (R8–R9)
- **FR-10.** SI `wmape_modelo > 0.70`, ENTONCES la recomendación DEBE incluir la advertencia
  explícita de baja confianza del forecast (R8).
- **FR-11.** DONDE el grupo sea FRUVER y `wmape_modelo > 0.60`, el sistema DEBE recomendar usar
  la venta real de los últimos 7 días como referencia en vez del forecast (R9).

### Motor determinista — Priorización (R10–R11)
- **FR-12.** El sistema DEBE ordenar las alertas según: (1) FRUVER en quiebre, (2) margen alto en
  quiebre, (3) sobrestock perecedero, (4) improductivo en ABARROTES/ASEO, (5) sobrestock no
  perecedero (R10).
- **FR-13.** SI hay más de 10 alertas del mismo tipo, ENTONCES el sistema DEBE mostrar las 5 de
  mayor `venta_bruta` histórica de los últimos 14 días (R11).

### Copiloto / LLM (traducción, no cálculo)
- **FR-14.** CUANDO el usuario haga una de las 6 preguntas operativas, el sistema DEBE responder
  con base en los resultados del motor determinista (no con cálculos del LLM).
- **FR-15.** El sistema DEBE traducir cada conclusión a lenguaje de negocio entendible por jefes
  de área no técnicos (R13).
- **FR-16.** CUANDO se genere una alerta, el sistema DEBE enrutarla al área destinataria
  (COMPRAS / INVENTARIOS / OPERACIONES) (R15).
- **FR-17.** El sistema DEBE poder generar un **resumen ejecutivo** para gerencia (problema,
  prioridades, impacto, acciones sugeridas).
- **FR-22.** DONDE exista interfaz web, el sistema DEBE permitir hacer las 6 preguntas, ver las
  alertas priorizadas y el resumen ejecutivo, mostrando siempre la evidencia (dato que respalda).

### Gobernanza y uso responsable de IA (R12, R14, R16, R17)
- **FR-18.** El sistema NO DEBE incluir en ninguna recomendación datos que no estén en las
  fuentes; SI un dato es incierto, ENTONCES DEBE declararlo (R12).
- **FR-19.** Cada recomendación DEBE citar el dato que la respalda: PDV, PLU, producto,
  stock_actual, stock_minimo, fecha y fuente (R14).
- **FR-20.** SI no hay información suficiente para una recomendación confiable, ENTONCES el
  sistema DEBE indicarlo y **escalar al equipo humano** (R16).
- **FR-21.** El sistema NO DEBE exponer datos de proveedores, precios y márgenes en interfaces
  de acceso público (R17).

## Requisitos no funcionales
- **NFR-1 (Determinismo):** misma entrada → misma salida en todos los cálculos críticos.
- **NFR-2 (Trazabilidad):** toda alerta es auditable hasta la fila/fuente de origen.
- **NFR-3 (Latencia):** una pregunta operativa se responde en segundos sobre el dataset dado.
- **NFR-4 (Portabilidad de modelo):** el LLM es intercambiable (provider-agnóstico).
- **NFR-5 (Resiliencia):** si el LLM o la red fallan, el motor determinista y las alertas siguen
  funcionando (degradación elegante a narración por plantilla).
- **NFR-6 (Confidencialidad):** segregación de campos sensibles según destinatario.

## Criterios de aceptación (Gherkin)
```gherkin
Escenario: Riesgo de quiebre por PDV
  Dado un PDV con un PLU cuyo stock_actual es menor al stock_minimo
  Cuando el usuario pregunta "¿qué productos tienen riesgo de quiebre esta semana?"
  Entonces el copiloto lista ese PLU con su PDV, stock actual y mínimo
  Y cita la fecha y la fuente (saldos)
  Y no incluye ningún producto cuyo stock sea mayor o igual al mínimo

Escenario: FRUVER crítico por cobertura
  Dado un PLU FRUVER cuya cobertura proyectada es menor a 3 días
  Cuando se construyen las alertas
  Entonces ese PLU aparece como riesgo CRÍTICO citando la cobertura en días

Escenario: Prioridad máxima por comentario operativo
  Dado un PLU en estado CRITICO con un comentario ALERTA_STOCK de los últimos 3 días
  Cuando se prioriza
  Entonces su prioridad es MÁXIMA

Escenario: Sobrestock perecedero urgente
  Dado un PLU en estado SOBRESTOCK del grupo CARNES
  Cuando se construyen las alertas
  Entonces se marca URGENTE por riesgo de merma y se enruta a OPERACIONES

Escenario: No inventar datos
  Dado que se pregunta por un PLU sin datos suficientes
  Cuando el copiloto responde
  Entonces declara que no tiene información suficiente y escala a humano
  Y no inventa cifras

Escenario: Forecast de baja confianza
  Dado un PLU con wmape_modelo mayor a 0.70
  Cuando se recomienda comprar
  Entonces la respuesta incluye la advertencia de baja confianza del forecast
```

## Decisiones documentadas (supuestos resueltos)
> Se explicitan en la presentación para mostrar criterio y transparencia (R12: si un dato es
> incierto, declararlo).

- **D-1 — Media histórica (R5):** ante la ausencia de histórico más largo en el dataset, la
  "media histórica" se calcula como la **venta diaria promedio sobre los 45 días entregados**
  por PDV × PLU. Es una aproximación honesta y suficiente para el MVP; con datos reales se
  usaría una ventana móvil más larga (p. ej. 90 días).
- **D-2 — "Hoy" del análisis:** como no hay reloj en vivo, todas las ventanas temporales
  ("últimos 3/7/14/20 días", "días sin venta") se anclan a la **fecha máxima del snapshot de
  saldos** (`max(saldos.fecha)`), que actúa como el "hoy" del corte. En producción sería la
  fecha del sistema.
- **D-3 — Interfaz:** además del motor (C) y el resumen ejecutivo (B), se construye una **UI
  web** (estilo FinanzasSR) para diferenciar la entrega y demostrar el copiloto en vivo. Si el
  tiempo aprieta, la UI es el último componente y el motor+resumen ya constituyen un MVP válido.

## Fuera de alcance (MVP de 2 horas)
- Integración real productiva con SQL Server, Power BI, Teams o correo (se **diseña** la
  arquitectura y se **simulan** los conectores; no se despliega).
- Reentrenamiento del modelo de forecast (se consume tal cual).
- Autenticación/roles productivos y multiempresa.
- Orquestación multi-agente (se menciona como evolución, no se implementa).
- Persistencia histórica de conversaciones / dashboards interactivos completos.
