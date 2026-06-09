# Copiloto Operativo — Retail

Copiloto de IA para decisiones de comercial e inventario en retail. **El motor calcula
(determinista, Pandas), el LLM traduce (lenguaje de negocio), la evidencia respalda.**
Construido con **Spec-Driven Development** (ver `specs/001-copiloto-operativo/`).

> Prueba técnica de Desarrollador de Agentes de IA. **Los datos del caso no se incluyen**
> en este repositorio público por confidencialidad (proveedores, precios y márgenes).

## Datos (no incluidos)
Coloca las 5 fuentes en `data/` como CSV con estos nombres y columnas para correr el proyecto:
- `ventas.csv` · `fecha, pdv, plu, producto, grupo, venta_unidades, venta_bruta, margen_cop`
- `saldos.csv` · `fecha, pdv, plu, producto, grupo, stock_actual, stock_minimo, estado_producto, proveedor, dias_sin_reposicion`
- `forecast.csv` · `fecha_corte, pdv, plu, producto, grupo, demanda_forecast_7d, demanda_forecast_30d, wmape_modelo, confianza`
- `comentarios.csv` · `fecha, hora, pdv, nombre_pdv, plu, producto, usuario, comentario, categoria_comentario`

## Estructura
```
data/              (no versionado) CSV de las fuentes — ver sección "Datos"
engine.py          Motor determinista (reglas R1–R11) + priorización + evidencia
copiloto.py        Las 6 preguntas → motor → narración (LLM o plantilla)
llm.py             Cliente LLM provider-agnóstico (Groq) + fallback
resumen_ejecutivo.py  KPIs + resumen para gerencia
connectors.py      Stubs SQL Server / Power BI / Teams / correo (producción)
app.py             UI Streamlit
test_reglas.py     Pruebas TDD de las reglas
entregables/       01 diagnóstico · 02 arquitectura · 04 presentación
specs/             spec.md · plan.md · tasks.md (Spec-Driven)
```

## Cómo correr
```bash
pip install -r requirements.txt
cp .env.example .env        # pega tu GROQ_API_KEY (opcional: sin ella usa plantilla)

python engine.py            # resumen de alertas
python copiloto.py          # las 6 preguntas en consola
python -m pytest -q         # pruebas (6 verdes)
streamlit run app.py        # interfaz web
```

## Reglas de negocio
R1–R11 = cálculo determinista (quiebre, sobrestock, rotación, priorización).
R12–R17 = gobernanza (no inventar, citar evidencia, enrutar por área, escalar, confidencialidad).
