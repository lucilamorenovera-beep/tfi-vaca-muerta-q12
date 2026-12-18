"""Figuras del informe final (sección 6, Datos).

Versiones para el informe de las figuras de defensa F03, F04 y F05, con criterios de
publicación académica: sin título dentro de la imagen (lo da la leyenda del documento),
sin rutas de archivos ni referencias internas a etapas o códigos de reglas, con leyenda
de colores y ejes con unidades. Los datos son los mismos que los de las figuras de defensa.

Uso: VM_DIR=<carpeta vm> FIG_OUT=<carpeta de salida> python figuras_informe.py
"""
import os
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle

BASE = os.environ.get("VM_DIR", str(Path(__file__).resolve().parents[1]))
OUT = os.environ.get("FIG_OUT", f"{BASE}/informe/figuras_informe")

for f in fm.findSystemFonts():
    if "Inter" in f:
        fm.fontManager.addfont(f)
mpl.rcParams.update({
    "font.family": "Inter", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": "#333", "axes.grid": True,
    "axes.grid.axis": "y", "grid.color": "#e3e3e0", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "figure.facecolor": "white", "savefig.dpi": 220,
    "savefig.bbox": "tight", "legend.frameon": False,
})
AZUL, AZUL_CLARO, SALMON, ROJO = "#2a78d6", "#86b6ef", "#f3c3ad", "#c4501f"
VERDE, NARANJA, TEXTO, GRIS = "#1baf7a", "#eb6834", "#222", "#b9c6d6"
fmt = lambda v: f"{v:,.0f}".replace(",", ".")


def guardar(fig, nombre):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(f"{OUT}/{nombre}.png")
    fig.savefig(f"{OUT}/{nombre}.svg")
    plt.close(fig)


# ---------- Embudo de la auditoría ----------
ETIQUETAS = [
    "Pozos de Vaca Muerta con producción de petróleo",
    "Pozos no petrolíferos",
    "Primera producción fuera de 2016–2025",
    "Sin 12 meses dentro del período publicado",
    "Sin registro de fractura en Vaca Muerta",
    "Fractura solo posterior a la producción",
    "Rama nula: pozo no horizontal",
    "Rama nula en pozo horizontal (dato faltante)",
    "Rama menor que 500 m",
]


def embudo():
    e = pd.read_csv(f"{BASE}/resultados/auditoria/02_embudo.csv")
    inicio, pasos, final = int(e.pozos.iloc[0]), e.pozos.iloc[1:-1].astype(int).tolist(), int(e.pozos.iloc[-1])
    assert len(pasos) == len(ETIQUETAS) - 1
    fig, ax = plt.subplots(figsize=(10, 4.6))
    quedan = inicio
    filas = [(ETIQUETAS[0], inicio, 0)]
    for lab, sale in zip(ETIQUETAS[1:], pasos):
        quedan -= sale
        filas.append((lab, quedan, sale))
    assert quedan == final
    n = len(filas)
    for i, (lab, q, sale) in enumerate(filas):
        y = n - 1 - i
        ax.barh(y, q, height=0.62, color=AZUL if i in (0, n - 1) else AZUL_CLARO)
        if sale:
            ax.barh(y, sale, left=q, height=0.62, color=SALMON)
            ax.text(q + sale + 30, y, f"−{fmt(sale)}", va="center", fontsize=9, color=ROJO)
        ax.text(q - 40, y, fmt(q), ha="right", va="center", fontsize=9, color="white", weight="bold")
    ax.set_yticks(range(n))
    ax.set_yticklabels([f[0] for f in reversed(filas)], fontsize=9.5)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, inicio * 1.1)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(lambda v, _: fmt(v))
    ax.set_xlabel("Cantidad de pozos")
    ax.legend(handles=[Patch(color=AZUL_CLARO, label="Pozos que permanecen"),
                       Patch(color=SALMON, label="Pozos excluidos en el paso")],
              loc="lower right", fontsize=9)
    guardar(fig, "embudo_auditoria")


# ---------- Cálculo de Q12 en dos pozos ----------
def calculo_q12():
    p = pd.read_csv(f"{BASE}/resultados/tabla/04_verificacion_produccion.csv")
    fig, axs = plt.subplots(2, 1, figsize=(10, 7.4), gridspec_kw=dict(hspace=0.62))
    casos = [
        (161998, "(a) Pozo 161998 (Vista)", pd.Period("2020-12"), "Fractura\n(10/12/2020)", None,
         "Refractura del 24/01/2026:\nposterior a la producción,\nse descarta"),
        (164010, "(b) Pozo 164010 (Shell)", pd.Period("2022-07"), "Fractura del 19/07/2022\n(15 meses antes)",
         pd.Period("2024-09"), None),
    ]
    for ax, (pid, tit, pfrac, lfrac, imp, refr) in zip(axs, casos):
        d = p[p.pozo == pid].copy()
        d["per"] = pd.PeriodIndex(d.mes, freq="M")
        meses = pd.period_range(d.per.min() - 2, d.per.max() + 1, freq="M")
        x = {m: i for i, m in enumerate(meses)}
        prim = d[d.prod_pet > 0].per.min()
        ventana = pd.period_range(prim, prim + 11, freq="M")
        ax.add_patch(Rectangle((x[ventana[0]] - 0.5, 0), 12, 10500, fc="#e6f0fb", ec="none", zorder=0))
        ax.text(x[ventana[0]] + 5.5, 10650, "Ventana de Q12: 12 meses calendario desde el primer mes con petróleo",
                ha="center", fontsize=8.5, color=AZUL)
        vals = dict(zip(d.per, d.prod_pet))
        for m in meses:
            if m in vals:
                ax.bar(x[m], vals[m], width=0.75, color=AZUL if m in ventana else GRIS, zorder=2)
        q = sum(vals.get(m, 0) for m in ventana)
        if imp is not None:
            v = (vals[imp - 1] + vals[imp + 1]) / 2
            q += v
            ax.bar(x[imp], v, width=0.75, fc="white", ec=AZUL, hatch="////", lw=1, zorder=2)
            ax.annotate(f"Mes no declarado por la operadora:\npromedio de los meses vecinos ({fmt(v)} m³)",
                        xy=(x[imp], v + 200), xytext=(x[imp] - 7.0, 8100), fontsize=8.5, color=TEXTO,
                        arrowprops=dict(arrowstyle="-", color="#666", lw=0.8))
        ax.annotate(f"Primer mes con petróleo\n({prim}: {fmt(vals[prim])} m³)", xy=(x[prim], 300),
                    xytext=((x[prim] - 1.0, 5300) if pid == 161998 else (x[prim] + 1.6, 7400)),
                    fontsize=8.5, color=TEXTO, ha="center", arrowprops=dict(arrowstyle="-", color="#666", lw=0.8))
        ax.text(len(meses) - 0.4, 8700, f"Q12 = {fmt(q)} m³", ha="right", fontsize=10.5, weight="bold", color=TEXTO)
        ax.set_xticks(range(len(meses)))
        ax.set_xticklabels([str(m) for m in meses], rotation=60, fontsize=8)
        ax.set_ylim(0, 11200)
        ax.set_xlim(-1.2, len(meses) - 0.3)
        ax.set_ylabel("Petróleo (m³/mes)")
        ax.yaxis.set_major_formatter(lambda v, _: fmt(v))
        ax.set_title(tit, fontsize=10.5, weight="bold", loc="left", pad=12)
        if pfrac in x:
            ax.axvline(x[pfrac], color=NARANJA, lw=1.5, ls="--")
            ax.text(x[pfrac] + 0.2, 9500, lfrac, color=NARANJA, fontsize=8.5, va="top")
        else:
            ax.annotate(lfrac, xy=(-1.1, 2600), xytext=(-0.9, 2600), fontsize=8.5, color=NARANJA, va="center",
                        arrowprops=dict(arrowstyle="<|-", color=NARANJA, lw=1.2))
        if refr:
            ax.text(len(meses) - 0.4, 7000, refr, ha="right", va="top", fontsize=8.5, color=NARANJA)
    axs[1].legend(handles=[Patch(color=AZUL, label="Meses incluidos en Q12"),
                           Patch(fc="white", ec=AZUL, hatch="////", label="Mes completado"),
                           Patch(color=GRIS, label="Meses fuera de la ventana")],
                  loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=3, fontsize=9)
    guardar(fig, "calculo_q12")


# ---------- Información disponible en cada momento ----------
def corchete(ax, x0, x1, y, alto, color, arriba=True):
    """Corchete horizontal fino entre x0 y x1."""
    d = alto if arriba else -alto
    ax.plot([x0, x0, x1, x1], [y, y + d, y + d, y], color=color, lw=1.1, solid_capstyle="butt")


def informacion_disponible():
    fig, ax = plt.subplots(figsize=(10, 3.7))
    ax.set_xlim(0, 10)
    ax.set_ylim(-1.75, 2.15)
    ax.axis("off")
    t0, y = 4.2, 0.0
    # región posterior al momento de la predicción
    ax.add_patch(Rectangle((t0, -0.42), 10 - t0, 0.84, fc="#f2f2f0", ec="none", hatch="////",
                           lw=0, zorder=0))
    ax.add_patch(Rectangle((t0, -0.42), 10 - t0, 0.84, fc="none", ec="#d9d9d6", hatch="////", lw=0, zorder=0))
    # eje temporal
    ax.annotate("", xy=(9.95, y), xytext=(0.05, y),
                arrowprops=dict(arrowstyle="-|>", color="#444", lw=1.1, shrinkA=0, shrinkB=0))
    eventos = [(0.8, "Perforación"), (2.6, "Terminación\n(fractura)"), (5.4, "Mes 1"), (8.2, "Mes 12")]
    for x, lab in eventos:
        ax.plot([x, x], [y - 0.09, y + 0.09], color="#444", lw=1.1)
        ax.text(x, y - 0.6, lab, ha="center", va="top", fontsize=9, color=TEXTO)
    ax.plot([t0, t0], [-0.48, 0.55], color=AZUL, lw=1.3, ls=(0, (4, 3)))
    ax.text(t0, -0.6, "Predicción ($t_0$)", ha="center", va="top", fontsize=9, color=AZUL, weight="bold")
    ax.text(9.95, y - 0.6, "Q12\nobservado", ha="right", va="top", fontsize=9, color=TEXTO)
    # corchetes superiores
    corchete(ax, 0.3, t0 - 0.08, 0.62, 0.16, AZUL)
    ax.text((0.3 + t0) / 2, 1.62, "Información disponible en $t_0$",
            ha="center", fontsize=9.5, color=AZUL, weight="bold")
    ax.text((0.3 + t0) / 2, 0.92, "Ubicación, operadora y\ndiseño de la terminación",
            ha="center", fontsize=9, color=TEXTO, linespacing=1.35)
    corchete(ax, t0 + 0.08, 9.7, 0.62, 0.16, "#777")
    ax.text((t0 + 9.7) / 2, 1.62, "Información posterior a $t_0$ (excluida)",
            ha="center", fontsize=9.5, color="#555", weight="bold")
    ax.text((t0 + 9.7) / 2, 0.92, "Producción, días efectivos, sistema de extracción,\nestado del pozo y refracturas",
            ha="center", fontsize=9, color=TEXTO, linespacing=1.35)
    # ventana de Q12
    corchete(ax, 5.4, 8.2, -1.35, 0.12, "#444")
    ax.text(6.8, -1.55, "Ventana de cálculo de Q12", ha="center", va="top", fontsize=9, color=TEXTO)
    guardar(fig, "informacion_disponible")


# ---------- Longitud de rama por año y partición ----------
def rama_por_anio():
    t = pd.read_csv(f"{BASE}/datos/procesados/tabla_pozos.csv")
    anios = list(range(2016, 2026))
    p95 = t[t.particion == "entrenamiento"].rama_m.quantile(0.95)
    color = {"entrenamiento": "#5b6b7f", "validacion": "#9aa6b5", "prueba": AZUL}
    fig, ax = plt.subplots(figsize=(10, 4.6))
    datos = [t.loc[t.anio_primera_produccion == a, "rama_m"].values for a in anios]
    bp = ax.boxplot(datos, positions=range(len(anios)), widths=0.55, patch_artist=True,
                    medianprops=dict(color="white", lw=1.8), whiskerprops=dict(color="#777", lw=0.9),
                    capprops=dict(color="#777", lw=0.9),
                    flierprops=dict(marker="o", ms=2.2, mfc="#999", mec="none"))
    for caja_, a in zip(bp["boxes"], anios):
        part = "entrenamiento" if a <= 2022 else "validacion" if a == 2023 else "prueba"
        caja_.set(facecolor=color[part], edgecolor="none")
    ax.axhline(p95, color="#444", lw=1, ls=(0, (4, 3)))
    ax.text(-0.45, p95 + 80, f"Percentil 95 del entrenamiento ({fmt(p95)} m)",
            ha="left", va="bottom", fontsize=8.5, color="#444")
    for x in (6.5, 7.5):
        ax.axvline(x, color="#cfcfcb", lw=0.9)
    ymax = 5600
    for x0, x1, lab, c in [(-0.3, 6.3, "Entrenamiento", "#5b6b7f"), (6.7, 7.3, "Validación", "#7b8796"),
                           (7.7, 9.3, "Prueba", AZUL)]:
        ax.plot([x0, x0, x1, x1], [ymax - 260, ymax - 140, ymax - 140, ymax - 260], color=c, lw=1.1)
        ax.text((x0 + x1) / 2, ymax - 80, lab, ha="center", va="bottom", fontsize=9, color=c, weight="bold")
    ax.set_xticks(range(len(anios)))
    ax.set_xticklabels(anios)
    ax.set_xlabel("Año de primera producción")
    ax.set_ylabel("Longitud de rama (m)")
    ax.set_ylim(0, ymax + 250)
    ax.set_xlim(-0.6, len(anios) - 0.4)
    ax.yaxis.set_major_formatter(lambda v, _: fmt(v))
    guardar(fig, "rama_por_anio")


# ---------- Flujo metodológico ----------
def flujo_metodologico():
    fig, ax = plt.subplots(figsize=(10, 3.9))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.9)
    ax.axis("off")
    w, h = 2.05, 0.62
    def nodo(x, y, texto, acento=False):
        ax.add_patch(Rectangle((x, y), w, h, fc="#eef3fa" if acento else "white",
                               ec=AZUL if acento else "#5b6b7f", lw=1.1))
        ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=9,
                color=TEXTO, linespacing=1.3)
    def une(x0, y0, x1, y1):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color="#5b6b7f", lw=1.0, shrinkA=0, shrinkB=0))
    xs = [0.2, 2.75, 5.3, 7.85]
    y1, y2 = 2.45, 0.55
    fila1 = ["Fuentes públicas\n(producción y fractura)", "Auditoría y\nreglas de limpieza",
             "Tabla pozo ×\nvariables y Q12", "Partición\ntemporal"]
    fila2 = [("Modelos candidatos\n(12 configuraciones)", False), ("Selección en\nvalidación (2023)", True),
             ("Evaluación única\nen prueba (2024–2025)", True), ("Análisis de errores\ny prototipo", False)]
    for x, t in zip(xs, fila1):
        nodo(x, y1, t)
    for x, (t, a) in zip(xs, fila2):
        nodo(x, y2, t, a)
    for k in range(3):
        une(xs[k] + w, y1 + h / 2, xs[k + 1], y1 + h / 2)
        une(xs[k] + w, y2 + h / 2, xs[k + 1], y2 + h / 2)
    # de la partición a los candidatos
    ax.plot([xs[3] + w / 2, xs[3] + w / 2], [y1, 1.75], color="#5b6b7f", lw=1.0)
    ax.plot([xs[3] + w / 2, xs[0] + w / 2], [1.75, 1.75], color="#5b6b7f", lw=1.0)
    une(xs[0] + w / 2, 1.75, xs[0] + w / 2, y2 + h)
    # corchetes
    for x0, x1, yb, lab in [(xs[0], xs[3] + w, y1 + h + 0.12, "Preparación de los datos (sección 6)"),
                            (xs[0], xs[2] + w, y2 - 0.12, "Modelado y evaluación (secciones 7 y 9)")]:
        d = 0.12 if yb > 2 else -0.12
        ax.plot([x0, x0, x1, x1], [yb, yb + d, yb + d, yb], color="#777", lw=1.0)
        ax.text((x0 + x1) / 2, yb + d + (0.08 if d > 0 else -0.08), lab, ha="center",
                va="bottom" if d > 0 else "top", fontsize=9, color="#555")
    guardar(fig, "flujo_metodologico")


# ---------- Partición temporal frente a aleatoria ----------
def particion_temporal_aleatoria():
    """Error absoluto medio sobre los mismos pozos de 2023 según el esquema de partición."""
    r = pd.read_csv(f"{BASE}/resultados/analisis/10_particion_resumen_todos.csv")
    modelos = [("referencia_por_area (a)", "Referencia por área (a)"), ("ridge (a)", "Ridge (a)"),
               ("random_forest (a)", "Random Forest (a)"), ("tabpfn (a)", "TabPFN (a)")]
    esquemas = [("temporal", "Temporal (entrenamiento 2016–2022)", AZUL, "o"),
                ("aleatoria_pad", "Aleatoria por PAD", "#9aa6b5", "s"),
                ("aleatoria", "Aleatoria por pozo", "#5b6b7f", "D")]
    fig, ax = plt.subplots(figsize=(10, 3.9))
    for i, (m, _) in enumerate(modelos):
        y = len(modelos) - 1 - i
        vals = [r[(r.modelo == m) & (r.esquema == e)].iloc[0].mae_pozos_2023_m3 for e, *_ in esquemas]
        ax.plot([min(vals), max(vals)], [y, y], color="#d0d0cc", lw=2.2, zorder=1)
        for v, (e, lab, c, mk) in zip(vals, esquemas):
            ax.scatter([v], [y], color=c, marker=mk, s=46, zorder=2, label=lab if i == 0 else None)
    ax.set_yticks(range(len(modelos)))
    ax.set_yticklabels([l for _, l in reversed(modelos)], fontsize=9.5)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#e3e3e0")
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Error absoluto medio en los pozos de 2023 (m³)")
    ax.xaxis.set_major_formatter(lambda v, _: fmt(v))
    ax.set_xlim(7000, 11800)
    ax.set_ylim(-0.6, len(modelos) - 0.4)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3, fontsize=9)
    guardar(fig, "particion_temporal_aleatoria")


# ---------- Arquitectura del prototipo y del asistente ----------
def arquitectura_solucion():
    fig, ax = plt.subplots(figsize=(10, 5.0))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.0)
    ax.axis("off")
    LINEA = "#5b6b7f"
    def caja(x, y, w, h, texto, acento=False, fs=8.6):
        ax.add_patch(Rectangle((x, y), w, h, fc="#eef3fa" if acento else "white",
                               ec=AZUL if acento else LINEA, lw=1.1))
        ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=fs,
                color=TEXTO, linespacing=1.3)
    def flecha(x0, y0, x1, y1, doble=False):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="<|-|>" if doble else "-|>", color=LINEA, lw=1.0,
                                    shrinkA=0, shrinkB=0))
    def grupo(x, y, w, h, titulo):
        ax.add_patch(Rectangle((x, y), w, h, fc="none", ec="#9aa6b5", lw=0.9, ls=(0, (4, 3))))
        ax.text(x + 0.1, y + h - 0.1, titulo, ha="left", va="top", fontsize=8.6, color="#555",
                fontweight="bold")
    # usuario
    caja(0.1, 2.2, 1.3, 0.7, "Usuario\n(Telegram)")
    # n8n
    grupo(1.85, 0.25, 4.9, 4.5, "Flujo de trabajo en n8n")
    caja(2.05, 3.3, 1.7, 0.8, "Control de acceso\n(usuario y clave)")
    caja(4.2, 3.2, 2.35, 1.0, "Agente de IA\n(interpreta y redacta)", acento=True)
    caja(2.05, 1.6, 4.5, 1.2,
         "Herramientas del agente\n\nestimar_referencia · estimar_tabpfn\nconsultar_pozo · enviar_por_mail", fs=8.4)
    caja(2.05, 0.45, 4.5, 0.85,
         "Pasos fijos, sin modelo de lenguaje\nregistro · pozos parecidos · gráfico de contexto · correo", fs=8.4)
    flecha(1.4, 2.65, 2.05, 3.55)
    flecha(3.75, 3.7, 4.2, 3.7)
    flecha(5.375, 3.2, 5.375, 2.8, doble=True)
    flecha(4.3, 1.6, 4.3, 1.3)
    flecha(2.05, 0.87, 1.4, 2.4)
    ax.text(1.62, 3.2, "consulta", fontsize=8, color="#555", ha="right")
    ax.text(1.62, 1.55, "respuesta", fontsize=8, color="#555", ha="right")
    # servicios externos
    grupo(7.1, 0.25, 2.8, 4.5, "Servicios")
    caja(7.3, 3.75, 2.4, 0.6, "Modelo de lenguaje\n(Gemini; respaldo Groq)")
    caja(7.3, 3.0, 2.4, 0.6, "Base Postgres\n(memoria de la conversación)")
    caja(7.3, 1.9, 2.4, 0.85, "Servicio de estimación\nTabPFN (a)\n(Google Colab, GPU)", acento=True)
    caja(7.3, 0.55, 2.4, 0.95, "Planillas de Google\n(usuarios, pozos 2016–2025,\nregistro de consultas)")
    flecha(6.55, 4.02, 7.3, 4.05, doble=True)
    flecha(6.55, 3.35, 7.3, 3.3, doble=True)
    flecha(6.55, 2.32, 7.3, 2.32, doble=True)
    flecha(6.55, 1.75, 7.3, 1.25, doble=True)
    flecha(6.55, 0.87, 7.3, 0.87, doble=True)
    guardar(fig, "arquitectura_solucion")


# ---------- Diferencia con la referencia en validación y en prueba ----------
def diferencias_validacion_prueba():
    val = pd.read_csv(f"{BASE}/resultados/validacion/08_bootstrap_vs_referencia.csv")
    pru = pd.read_csv(f"{BASE}/resultados/prueba/09_bootstrap_vs_referencia.csv")
    pru = pru[pru.periodo == "total"]
    nombres = {"referencia_por_area (b)": "Referencia por área (b)", "ridge (a)": "Ridge (a)",
               "ridge (b)": "Ridge (b)", "random_forest (a)": "Random Forest (a)",
               "random_forest (b)": "Random Forest (b)", "lightgbm (a)": "LightGBM (a)",
               "lightgbm (b)": "LightGBM (b)", "tabpfn (a)": "TabPFN (a)", "tabpfn (b)": "TabPFN (b)",
               "tabicl (a)": "TabICL (a)", "tabicl (b)": "TabICL (b)"}
    modelos = list(nombres)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.axvline(0, color="#444", lw=1)
    for i, m in enumerate(modelos):
        y0 = len(modelos) - 1 - i
        for d, c, dy, lab in [(val, "#9aa6b5", 0.17, "Validación 2023 (232 pozos, 63 PAD)"),
                              (pru, AZUL, -0.17, "Prueba 2024–2025 (619 pozos, 153 PAD)")]:
            f = d[d.modelo_a == m].iloc[0]
            ax.plot([f.ic95_inf_m3, f.ic95_sup_m3], [y0 + dy] * 2, color=c, lw=2.2,
                    solid_capstyle="butt", label=lab if i == 0 else None)
            ax.plot(f.diferencia_mae_m3, y0 + dy, "o", color=c, ms=6, mec="white", mew=0.8)
    ax.set_yticks(range(len(modelos)))
    ax.set_yticklabels([nombres[m] for m in modelos][::-1])
    ax.set_xlabel("Diferencia de MAE con la referencia por área (a) (m³), con intervalo de confianza del 95 %")
    ax.xaxis.set_major_formatter(lambda v, _: fmt(v))
    ax.grid(axis="x", color="#e3e3e0")
    ax.grid(axis="y", visible=False)
    ax.set_ylim(-0.6, len(modelos) - 0.4)
    ax.text(-150, len(modelos) - 0.25, "← menor error que la referencia", ha="right", va="bottom",
            fontsize=8.5, color="#555")
    ax.text(150, len(modelos) - 0.25, "mayor error →", ha="left", va="bottom", fontsize=8.5, color="#555")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=9)
    guardar(fig, "diferencias_validacion_prueba")


# ---------- Sección 10: error por tramo de rama ----------
def error_por_rama():
    d = pd.read_csv(f"{BASE}/resultados/analisis/10_error_por_rama.csv")
    tramos = ["< 2000", "2000–2500", "2500–3000", "3000–3500", "3500–4000", "4000–4477", "> 4477"]
    series = [("referencia_por_area (a)", "Referencia por área (a)", "#555", "-", "o"),
              ("ridge (a)", "Ridge (a)", NARANJA, "--", "s"),
              ("ridge (b)", "Ridge (b)", NARANJA, "-", "s"),
              ("random_forest (b)", "Random Forest (b)", VERDE, "-", "^"),
              ("tabpfn (a)", "TabPFN (a)", AZUL, "-", "D")]
    n = d[d.modelo == "referencia_por_area (a)"].set_index("grupo").n_pozos
    fig, ax = plt.subplots(figsize=(10, 4.8))
    x = range(len(tramos))
    for m, lab, c, ls, mk in series:
        v = d[d.modelo == m].set_index("grupo").mae_m3.reindex(tramos)
        ax.plot(x, v.values, ls=ls, marker=mk, color=c, lw=1.8, ms=5, label=lab)
    ax.axvspan(5.5, 6.5, color="#eeeeec", zorder=0)
    ax.text(6, 36800, "Fuera del rango\nde entrenamiento", ha="center", va="top", fontsize=8.5, color="#555")
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{t}\n(n = {int(n[t])})" for t in tramos], fontsize=9)
    ax.set_xlabel("Longitud de la rama (m)")
    ax.set_ylabel("MAE (m³)")
    ax.set_ylim(0, 37500)
    ax.yaxis.set_major_formatter(lambda v, _: fmt(v))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=5, fontsize=9)
    guardar(fig, "error_por_rama")


# ---------- Sección 10: importancia por permutación ----------
def importancia_permutacion():
    archivos = [("ridge_b", "Ridge (b)", NARANJA), ("rf_a", "Random Forest (a)", VERDE),
                ("tabpfn_a", "TabPFN (a)", AZUL)]
    grupos = [("Tamaño de la terminación (rama, etapas, arena, agua)", "Tamaño de la terminación\n(rama, etapas, arena y agua)"),
              ("Intensidades por metro", "Intensidades por metro"),
              ("Ubicación (coordenadas y área)", "Ubicación\n(coordenadas y área)"),
              ("Operadora", "Operadora"),
              ("Presión y tipo de terminación", "Presión y tipo\nde terminación"),
              ("Año", "Año")]
    fig, ax = plt.subplots(figsize=(10, 5.0))
    alto = 0.26
    for j, (a, lab, c) in enumerate(archivos):
        d = pd.read_csv(f"{BASE}/resultados/analisis/10_permutacion_{a}.csv")
        d = d[d.tipo == "grupo"].set_index("pieza")
        for i, (g, _) in enumerate(grupos):
            y = len(grupos) - 1 - i + (1 - j) * alto
            f = d.loc[g]
            ax.barh(y, f.aumento_mae_m3, height=alto, color=c, label=lab if i == 0 else None)
            ax.errorbar(f.aumento_mae_m3, y, xerr=f.desvio_m3, color="#333", lw=0.8, capsize=2)
    ax.axvline(0, color="#444", lw=1)
    ax.set_yticks(range(len(grupos)))
    ax.set_yticklabels([g[1] for g in grupos][::-1], fontsize=9)
    ax.set_xlabel("Aumento del MAE al permutar el grupo de variables (m³)")
    ax.xaxis.set_major_formatter(lambda v, _: fmt(v))
    ax.grid(axis="x", color="#e3e3e0")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, fontsize=9)
    guardar(fig, "importancia_permutacion")


if __name__ == "__main__":
    embudo()
    calculo_q12()
    informacion_disponible()
    rama_por_anio()
    flujo_metodologico()
    particion_temporal_aleatoria()
    arquitectura_solucion()
    diferencias_validacion_prueba()
    error_por_rama()
    importancia_permutacion()
