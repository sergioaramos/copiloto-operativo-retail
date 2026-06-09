# 01 · Diagnóstico del problema
### Copiloto Operativo Mercaldas — Comercial e Inventario

> **Cómo se construyó esto:** con **Spec-Driven Development**. Antes de una línea de
> código documenté el QUÉ y el PORQUÉ (`spec.md`), el CÓMO (`plan.md`), las tareas
> (`tasks.md`) y las pruebas (TDD). El código es el resultado de ese diseño, no una
> improvisación. Esto hace la solución trazable, mantenible y explicable.

---

## 1. El problema (en lenguaje de negocio)
El área comercial, de compras e inventarios decide **manual y lento**, con información
**dispersa** (bases de datos, Excel, correos de administradores de cada PDV y tableros de
Power BI). Las alertas de **quiebre** (quedarse sin producto) y **sobrestock** (exceso que se
daña) llegan **tarde**, cuando el daño ya está hecho: ventas perdidas y merma.

**Cuatro dolores concretos:**
| Dolor | Qué significa | Costo |
|---|---|---|
| Velocidad | Revisar ventas, saldos, rotación y forecast toma **horas/semana** | Tiempo del equipo |
| Fragmentación | Datos en PLU × PDV, correos, Excel y Power BI sin integrar | Errores, retrabajo |
| Reactividad | Las alertas llegan cuando el producto ya se agotó o se dañó | Venta perdida + merma |
| Comunicación | No hay traducción de lo técnico al lenguaje de gerencia | Decisiones lentas |

## 2. Usuarios / actores
- **Compras** → decide reposiciones y negocia con proveedores.
- **Inventarios** → ajustes de stock, conteos físicos, control de improductivo.
- **Operaciones (admin. de PDV)** → exhibición, calidad, merma, rotación física.
- **Gerencia comercial** → necesita el "qué y por qué" en lenguaje de negocio.

## 3. Proceso afectado y decisiones a mejorar
```
HOY:  datos dispersos → revisión manual (horas) → alertas tardías → decisión reactiva
META: datos → motor de reglas (segundos) → alertas priorizadas + explicación → decisión a tiempo
```
Decisiones que el copiloto mejora:
1. **¿Qué repongo y dónde, antes de agotarme?** (quiebre)
2. **¿Qué muevo/rebajo antes de que se dañe?** (sobrestock perecedero)
3. **¿Qué reviso primero?** (priorización)
4. **¿Qué disparo como alerta automática y a quién?**
5. **¿Cómo se lo explico a gerencia?**

## 4. Datos críticos (y por qué)
| Fuente | Para qué decisión | Dato clave |
|---|---|---|
| **saldos** (snapshot) | Quiebre / sobrestock | `stock_actual`, `stock_minimo`, `estado_producto` |
| **ventas** (45 días) | Rotación, impacto, prioridad | `venta_unidades`, `venta_bruta`, `margen_cop` |
| **forecast** (7/30d) | Cobertura proyectada | `demanda_forecast_7d`, `wmape_modelo`, `confianza` |
| **comentarios** | Escalamiento (proveedor, exhibición) | `comentario`, `categoria_comentario` |
| **reglas_negocio** | La lógica determinista | 17 reglas R1–R17 |

**Cobertura del caso:** 5 PDV · 37 PLU · 45 días de ventas.
**Foto actual (corte 2026-05-30):** 67 alertas (65 quiebre, 2 sobrestock perecedero), 59 PLUs
con forecast de baja confianza.

## 5. Riesgos si la IA se equivoca (y cómo los controlo)
| Riesgo | Impacto | Mitigación en el diseño |
|---|---|---|
| **Alucinación de cifras** | Comprar de más/menos → plata real | Los números los calcula **Pandas determinista**, no el LLM (R12) |
| **Recomendación sin sustento** | Pérdida de confianza | Cada alerta **cita la evidencia**: PDV, PLU, stock, fecha (R14) |
| **Decidir con forecast malo** | Sobrecompra | Se **advierte** cuando WMAPE es alto (R8/R9) |
| **Exponer datos sensibles** | Fuga de info | Proveedor/precio/margen **ocultos** en vista pública (R17) |
| **IA caída** | Sistema inútil | **Fallback a plantilla** determinista (NFR-5) |
| **Falta de datos** | Decisión a ciegas | El sistema lo **declara y escala a un humano** (R16) |

> **Principio rector:** *el motor calcula, el LLM traduce, la evidencia respalda.* En decisiones
> que mueven dinero, la IA **nunca** es la fuente del número.
