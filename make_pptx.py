"""Genera la presentación ejecutiva (.pptx) con tema claro. python make_pptx.py"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

TEAL = RGBColor(0x0D, 0x73, 0x77)
GOLD = RGBColor(0xC9, 0xA2, 0x30)
DARK = RGBColor(0x0F, 0x17, 0x2A)
GRAY = RGBColor(0x55, 0x5F, 0x70)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

SLIDES = [
    ("Copiloto Operativo Mercaldas",
     ["Decisiones de comercial e inventario, asistidas por IA",
      "Sergio Ramos · Desarrollador de Agentes de IA · 2026",
      "Construido con metodología Spec-Driven Development"], "portada"),
    ("El problema",
     ["Decisiones manuales y lentas; datos dispersos (BD, Excel, correos, Power BI)",
      "Alertas de quiebre / sobrestock llegan TARDE → venta perdida + merma",
      "Revisar 5 tiendas × 37 productos toma horas cada semana",
      "No hay traducción de lo técnico al lenguaje de gerencia"], None),
    ("La solución en una frase",
     ["EL MOTOR CALCULA · EL LLM TRADUCE · LA EVIDENCIA RESPALDA",
      "Cálculos críticos: deterministas (Pandas, 17 reglas de negocio)",
      "La IA solo traduce a lenguaje de negocio y enruta por área",
      "En decisiones que mueven dinero, la IA nunca es la fuente del número"], None),
    ("Arquitectura",
     ["Fuentes (Excel/SQL) → Motor Pandas (R1–R11) → Copiloto (LLM) → UI",
      "Motor: Python + Pandas · LLM: Groq Llama 3.3 (intercambiable) · UI: Streamlit",
      "Producción: SQL Server (origen) → motor → Power BI / Teams / correo",
      "Cron diario corre el motor y empuja alertas por área"], None),
    ("Criterio de IA: regla vs LLM",
     ["DETERMINISTA (R1–R11): quiebre, sobrestock, rotación, priorización",
      "LLM (R13/R15): redacta a negocio y enruta por área",
      "GOBERNANZA (R12/R14/R16/R17): no inventa, cita evidencia, escala, confidencialidad",
      "Separé con criterio lo que debe ser exacto de lo que debe ser legible"], None),
    ("Demo en vivo",
     ["Alertas: 67 priorizadas (R10); filtro por área = Compras",
      "Copiloto P1: '¿qué se agota esta semana?' → texto + tabla + evidencia",
      "Resiliencia: apago la IA → responde igual por plantilla (NFR-5)",
      "Confidencialidad: toggle 'Vista interna' → aparece/oculta proveedor y margen (R17)"], None),
    ("Impacto y valor",
     ["De horas → segundos en revisión de inventario",
      "Menos venta perdida (anticipa quiebre) y menos merma (sobrestock perecedero)",
      "Hoy: 67 alertas priorizadas; 59 con forecast de baja confianza señalados",
      "Indicadores: % quiebres evitados, merma reducida, tiempo de análisis, adopción"], None),
    ("Riesgos y control",
     ["Alucinación → cálculo determinista (R12); sin sustento → evidencia (R14)",
      "Forecast malo → advertencia (R8/R9); IA caída → plantilla (NFR-5)",
      "Datos sensibles → ocultos (R17); falta de info → escala a humano (R16)"], None),
    ("Metodología: Spec-Driven",
     ["specify → plan → tasks → tests (TDD) → implement",
      "Documenté QUÉ/PORQUÉ y CÓMO antes de codear; pruebas antes que código",
      "Trazable (cada línea mapea a un requisito), mantenible y explicable",
      "No es vibe coding: es diseño riguroso"], None),
    ("Próximos pasos",
     ["Conectar SQL Server real + push a Teams / Power BI",
      "Sugerencia de cantidad de reposición (con aviso de confianza)",
      "Lector de comentarios (NLP) y memoria de conversación",
      "Evolución a agente multi-herramienta (ReAct) y multi-área"], None),
    ("Gracias",
     ["Un copiloto que decide con reglas, comunica con IA y nunca inventa",
      "Construido con criterio y método (Spec-Driven)",
      "¿Preguntas?"], "portada"),
]
NOTES = {
    1: "Horas de revisión y alertas tardías = ventas perdidas y merma. Datos sin integrar.",
    5: "Este es el punto que más evalúan: qué calcula la regla y qué delega al LLM.",
    8: "Explicar '0 prioridad máxima': R3 exige comentario <=3 días; los del dataset son de hace 5. La regla está, no dispara.",
}

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

for idx, (titulo, bullets, tipo) in enumerate(SLIDES):
    s = prs.slides.add_slide(blank)
    # fondo blanco
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = WHITE
    # barra superior teal
    bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.18))
    bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()

    portada = tipo == "portada"
    top = Inches(2.6) if portada else Inches(0.7)
    tb = s.shapes.add_textbox(Inches(0.8), top, Inches(11.7), Inches(1.2))
    p = tb.text_frame.paragraphs[0]
    p.text = titulo
    p.font.size = Pt(40 if portada else 30)
    p.font.bold = True
    p.font.color.rgb = TEAL
    if portada:
        p.alignment = PP_ALIGN.CENTER

    body = s.shapes.add_textbox(Inches(0.9), Inches(3.9) if portada else Inches(1.9),
                                Inches(11.5), Inches(4.5))
    tf = body.text_frame; tf.word_wrap = True
    for j, b in enumerate(bullets):
        par = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        par.text = ("• " + b) if not portada else b
        par.font.size = Pt(20 if portada else 18)
        par.font.color.rgb = GRAY if portada else DARK
        if portada:
            par.alignment = PP_ALIGN.CENTER
        par.space_after = Pt(10)
    # resaltar la frase clave de la slide 3
    if idx == 2:
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = GOLD
        tf.paragraphs[0].font.size = Pt(20)

    if idx in NOTES:
        s.notes_slide.notes_text_frame.text = NOTES[idx]

out = os.path.join(os.path.dirname(__file__), "entregables", "04_presentacion.pptx")
prs.save(out)
print("PPTX creado:", out, "·", len(SLIDES), "slides")
