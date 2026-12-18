"""Etapa 11 — Figuras del prototipo y del asistente por Telegram.
TFI Vaca Muerta — Lucila Moreno. Código generado con IA (Claude); ver la declaración en
documentacion/11_prototipo_y_asistente.md. Actualizado el 02/12/2026: modelo de lenguaje (Gemini con
Gemini 3.5 Flash Lite y respaldo Groq gpt-oss-20b desde el 09/12; antes Mistral), controles fijos y repetición de la prueba 22 (F18 y 11_evaluacion_asistente).

Genera, desde la carpeta vm/ (python src/figuras_entregables/e11_prototipo.py):
  - informe/figuras/F18_asistente_telegram.png / .svg  (figura de defensa: cómo está armado el asistente)
  - resultados/prototipo/11_ejemplo_grafico_contexto.png  (recreación del gráfico que manda el bot)
  - resultados/prototipo/11_evaluacion_asistente.png      (resultado de las 22 pruebas del asistente)
  - resultados/prototipo/11_verificacion_tabpfn.png       (TabPFN del prototipo frente al de la prueba)

Datos: prototipo/datos/pozos_2016_2025.csv (huella SHA-256 verificada antes de leer). Las cifras que no
salen de ese archivo están escritas abajo con su fuente: las estimaciones del ejemplo (ejecución 1804 de
n8n, 26/11/2026), la evaluación (planilla «TFI Vaca Muerta - Registro del bot», pestaña «Evaluación») y la
verificación de TabPFN (salida de verificar_tabpfn.py en Colab, 25/11/2026). No se elige ni se ajusta nada.
"""
import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import caja, flecha, lienzo, TEXT, MUTED  # noqa: E402

VM = Path(os.environ.get("VM_DIR", Path(__file__).resolve().parents[2]))
DATOS = VM / "prototipo" / "datos" / "pozos_2016_2025.csv"
HUELLA = "336e811a7f9d97d43c837843a19541acbdd81234568d3cba21b3db4009fe9aed"
SAL = VM / "resultados" / "prototipo"
FIG = VM / "informe" / "figuras"

AZUL, NARANJA, VERDE, GRIS = "#2980b9", "#d35400", "#1e8449", "#7f8c8d"
MAE = {"ref": 13087, "tabpfn": 10488}            # prueba 2024–2025, etapa 9
EJEMPLO = {"area": "LOMA CAMPANA", "rama_m": 3000, "etapas": 48, "arena_t": 9000,
           "tabpfn": 37700}                       # TabPFN redondeado a la centena, ejecución 1804
EVALUACION = [("Ronda 1 (25/11)\n17 pruebas", 14, 3), ("Ronda 2 (25/11)\n3 repetidas tras corregir", 17, 0),
              ("Ronda 3 (26/11)\n5 funciones nuevas", 4, 1), ("Ronda 4 (02/12)\nla 22 repetida tras corregir", 5, 0)]
VERIF = {"CPU (Colab sin GPU)": 3.85, "GPU T4 (Colab)": 0.2014}   # diferencia relativa máxima, %
TOLERANCIA = 2.0
fmt = lambda v: f"{v:,.0f}".replace(",", ".")


def leer():
    h = hashlib.sha256(DATOS.read_bytes()).hexdigest()
    assert h == HUELLA, f"la huella de {DATOS.name} no coincide"
    return pd.read_csv(DATOS)


def guardar(fig, carpeta, nombre, svg=False):
    carpeta.mkdir(parents=True, exist_ok=True)
    fig.savefig(carpeta / f"{nombre}.png")
    if svg:
        fig.savefig(carpeta / f"{nombre}.svg")
    plt.close(fig)


def parecidos(d, pozo, k=5):
    """Mismo criterio que el nodo «Pozos parecidos» de n8n (pozos_parecidos_paso.js)."""
    esc = {"rama_m": 696.1, "etapas_1000": 2.92, "arena_m": 0.642, "agua_m": 5.457, "anio": 2.6}
    base = d[d.area == pozo["area"]]
    base = base if len(base) >= 5 else d
    obj = {"rama_m": pozo["rama_m"], "etapas_1000": pozo["etapas"] / pozo["rama_m"] * 1000,
           "arena_m": pozo["arena_t"] / pozo["rama_m"], "anio": 2026}
    x = pd.DataFrame({"rama_m": base.rama_m.round(), "etapas_1000": base.etapas.round() / base.rama_m.round() * 1000,
                      "arena_m": base.arena_t.round() / base.rama_m.round(), "anio": base.anio_primera_produccion})
    dist = np.sqrt(sum(((x[c] - obj[c]) / esc[c]) ** 2 for c in obj) / len(obj))
    return base.assign(dist=dist).nsmallest(k, "dist")


def f18_asistente():
    fig, ax = lienzo(13, 8.0, 26, 16)
    ax.text(0.2, 15.5, "Cómo está armado el asistente del TFI (Telegram + n8n)", fontsize=13, weight="bold", color=TEXT)
    ax.text(0.2, 14.85, "Las cifras salen de las herramientas y de pasos fijos; el modelo de lenguaje entiende la pregunta y redacta.",
            fontsize=9.5, color=MUTED)
    yb, hb = 10.3, 2.2
    caja(ax, 0.2, yb, 3.3, hb, "Usuario\nen Telegram", fc="#f4f6f8", size=10, weight="bold")
    caja(ax, 4.3, yb, 5.2, hb, "Control de acceso\nusuario y clave (planilla Usuarios)\nsesión de 12 h · comandos\npedido de historial → /historial", size=8.0)
    caja(ax, 10.3, yb, 5.0, hb, "Agente de IA\nGemini 3.5 Flash Lite\n(respaldo: Groq gpt-oss-20b)\nentiende y redacta", fc="#fdf2e9", ec=NARANJA, size=8.5, weight="bold")
    flecha(ax, 3.5, yb + hb / 2, 4.3, yb + hb / 2); flecha(ax, 9.5, yb + hb / 2, 10.3, yb + hb / 2)
    herr = [("estimar_referencia\nmediana por área (en n8n)", "#eaf2f8", AZUL),
            ("estimar_tabpfn: TabPFN v2,\n5 semillas, Colab GPU + ngrok", "#fbeee6", NARANJA),
            ("consultar_pozo\ndatos reales de un pozo", "#eef2f7", "#5a6b82"),
            ("enviar_por_mail\na pedido (Brevo)", "#eef2f7", "#5a6b82")]
    ax.text(16.2, 13.9, "Herramientas que llama el agente", fontsize=9, weight="bold", color=TEXT)
    for i, (t, fc, ec) in enumerate(herr):
        y = 12.0 - i * 1.75
        caja(ax, 16.2, y, 4.9, 1.45, t, fc=fc, ec=ec, size=7.9)
        flecha(ax, 15.3, yb + hb / 2, 16.2, y + 0.72, lw=1.0)
    caja(ax, 21.9, 9.9, 3.9, 3.0, "Cifras de las\nherramientas\n(no las inventa\nel modelo)", fc="#e9f7ef", ec=VERDE, size=8.5, weight="bold", color=VERDE)
    flecha(ax, 21.1, 11.4, 21.9, 11.4, color=VERDE)
    ax.text(5.0, 5.75, "Después de responder: pasos fijos, sin modelo de lenguaje", fontsize=9, weight="bold", color=TEXT)
    pasos = [("Control de la respuesta\n(no afirma envíos\nsin la herramienta)", "#fdf2e9"), ("Respuesta en Telegram", "#f4f6f8"),
             ("Registro de la consulta\n(planilla Registro)", "#eef2f7"),
             ("Pozos parecidos\n(5 reales, planilla Pozos)", "#e9f7ef"), ("Gráfico de contexto\n(QuickChart)", "#e9f7ef"),
             ("Mail con tabla\nde pozos si activó\n/mail (Brevo)", "#eef2f7")]
    for i, (t, fc) in enumerate(pasos):
        x = 0.2 + i * 4.3
        caja(ax, x, 3.4, 3.9, 1.8, t, fc=fc, size=7.8)
        if i:
            flecha(ax, x - 0.4, 4.3, x, 4.3, lw=1.0)
    flecha(ax, 12.8, yb, 2.15, 5.2, ls="--", lw=1.0)
    ax.text(0.2, 2.5, "Comandos: /ayuda · /ejemplo · /areas · /mail correo (también manda la última consulta) · "
            "/historial (lee el Registro y manda las últimas consultas) · /salir", fontsize=8.6, color=MUTED)
    ax.text(0.2, 1.8, "Evaluación: 22 pruebas (18 bien y 4 parciales en el primer intento; las 4 quedaron bien tras corregir); "
            "cada cifra se comparó con la salida de las herramientas en n8n.", fontsize=8.6, color=MUTED)
    ax.text(0.2, 1.1, "Límites: estimación para planificación con supervisión humana; no optimiza diseños de fractura; "
            "avisa ramas > 4477 m, áreas sin historia y datos fuera de rango.", fontsize=8.6, color=MUTED)
    guardar(fig, FIG, "F18_asistente_telegram", svg=True)


def ejemplo_grafico(d):
    lc = d[d.area == EJEMPLO["area"]]
    ref = float(lc.q12_m3.median())
    bins = np.arange(0, 105001, 5000)
    q = np.minimum(lc.q12_m3.values, 102499)
    cuentas, _ = np.histogram(q, bins=bins)
    par = parecidos(d, EJEMPLO)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.bar(bins[:-1] + 2500, cuentas, width=4200, color=GRIS, alpha=0.5, label=f"Pozos del área ({len(lc)})")
    ax.axvspan(EJEMPLO["tabpfn"] - MAE["tabpfn"], EJEMPLO["tabpfn"] + MAE["tabpfn"], color=NARANJA, alpha=0.10,
               label=f"TabPFN ± MAE de la prueba ({fmt(MAE['tabpfn'])} m³)")
    ax.axvline(ref, color=AZUL, lw=2.5, label=f"Referencia por área: {fmt(round(ref, -2))} m³")
    ax.axvline(EJEMPLO["tabpfn"], color=NARANJA, lw=2.5, label=f"TabPFN (a): {fmt(EJEMPLO['tabpfn'])} m³")
    paso, apil = cuentas.max() * 0.07, {}
    for v in par.q12_m3:
        i = min(int(v // 5000), 20); apil[i] = apil.get(i, 0) + 1
        ax.plot(v, cuentas[i] + paso * apil[i], marker="v", ms=12, color=VERDE, mec="white", ls="none")
    ax.plot([], [], marker="v", ms=10, color=VERDE, ls="none", label="Pozos de diseño parecido (Q12 real)")
    ax.set_xlim(0, 105000)
    ax.set_xticks(bins[::2]); ax.set_xticklabels([f"{b // 1000}" for b in bins[::2]])
    ax.set_xlabel("Q12 (miles de m³)"); ax.set_ylabel("Cantidad de pozos")
    ax.set_title(f"Ejemplo: Loma Campana, rama 3000 m, 48 etapas, 9000 t de arena")
    ax.legend(fontsize=8.5, frameon=False, loc="upper right")
    guardar(fig, SAL, "11_ejemplo_grafico_contexto")
    return ref, par


def evaluacion():
    fig, ax = plt.subplots(figsize=(9, 3.4))
    nombres = [e[0] for e in EVALUACION][::-1]
    bien = [e[1] for e in EVALUACION][::-1]; parcial = [e[2] for e in EVALUACION][::-1]
    ax.barh(nombres, bien, color=VERDE, label="bien")
    ax.barh(nombres, parcial, left=bien, color="#f0b27a", label="parcial")
    for i, (b, p) in enumerate(zip(bien, parcial)):
        ax.text(b / 2, i, str(b), va="center", ha="center", color="white", weight="bold")
        if p:
            ax.text(b + p / 2, i, str(p), va="center", ha="center", color=TEXT, weight="bold")
    ax.set_xlabel("Pruebas"); ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False)
    ax.set_title("Evaluación del asistente por ronda: ninguna prueba quedó mal")
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    guardar(fig, SAL, "11_evaluacion_asistente")


def verificacion():
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    k = list(VERIF); v = [VERIF[x] for x in k]
    ax.barh(k, v, color=["#c0392b", VERDE])
    ax.axvline(TOLERANCIA, color=TEXT, ls="--", lw=1.2)
    ax.text(TOLERANCIA + 0.05, 1.35, "tolerancia 2 %", fontsize=9, color=TEXT)
    for i, x in enumerate(v):
        ax.text(x + 0.05, i, f"{x:.2f} %".replace(".", ","), va="center", fontsize=10, weight="bold")
    ax.set_xlim(0, 4.6); ax.set_xlabel("Diferencia relativa máxima con predicciones.csv (100 predicciones)")
    ax.grid(axis="x", color="#e3e3e0"); ax.grid(axis="y", visible=False)
    ax.set_title("TabPFN del prototipo frente al de la prueba (20 pozos × 5 semillas)")
    guardar(fig, SAL, "11_verificacion_tabpfn")


if __name__ == "__main__":
    d = leer()
    f18_asistente()
    ref, par = ejemplo_grafico(d)
    evaluacion()
    verificacion()
    print(f"[OK] {len(d)} pozos; referencia Loma Campana {ref:.1f} m³")
    print("Pozos parecidos:", ", ".join(f"{int(i)} ({fmt(q)} m³)" for i, q in zip(par.idpozo, par.q12_m3)))
