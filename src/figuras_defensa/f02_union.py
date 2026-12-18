import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from estilo import *
fig, ax = lienzo(12.4, 7.8, 12.4, 7.6); ax.set_ylim(-0.35, 7.6)
ax.text(0, 7.35, "Cómo se arma una fila de la tabla: unión de producción y fractura por idpozo (pozo 161998, Vista)",
        fontsize=12.5, weight="bold", color=TEXT)

def tabla_txt(x, y, cols, filas, anchos, titulo, sub, fc_head="#dfe7f2", tach=None, marcar=None):
    ax.text(x, y + 0.42, titulo, fontsize=10.5, weight="bold", color=TEXT)
    ax.text(x, y + 0.17, sub, fontsize=8.3, color=MUTED)
    h = 0.27; xs = [x]
    for a in anchos[:-1]: xs.append(xs[-1] + a)
    ax.add_patch(Rectangle((x, y - h), sum(anchos), h, fc=fc_head, ec="none"))
    for xi, c in zip(xs, cols): ax.text(xi + 0.05, y - h/2, c, fontsize=7.8, weight="bold", va="center", color=TEXT)
    for i, f in enumerate(filas):
        yy = y - h*(i+2)
        if marcar and i in marcar:
            ax.add_patch(Rectangle((x, yy), sum(anchos), h, fc=marcar[i], ec="none"))
        for xi, v in zip(xs, f):
            ax.text(xi + 0.05, yy + h/2, v, fontsize=7.8, va="center", color=MUTED if (tach and i in tach) else TEXT)
        if tach and i in tach:
            ax.plot([x, x + sum(anchos)], [yy + h/2]*2, color="#c4501f", lw=1)
    return y - h*(len(filas)+1)

# Producción
prod = [("161998","2021-01","0","—"),("161998","2021-02","927","1"),("161998","2021-03","7.651","2"),
        ("161998","2021-04","9.413","3"),("","…","…","…"),("161998","2021-12","3.013","11"),
        ("161998","2022-01","3.054","12"),("161998","2022-02","2.460","—")]
yb = tabla_txt(0.1, 6.55, ["idpozo","mes","prod_pet (m³)","mes de Q12"], prod, [0.75,0.75,1.05,0.85],
               "Producción mensual", "431.322 filas · una por pozo y mes",
               marcar={i: "#e6f0fb" for i in [1,2,3,4,5,6]})
ax.text(0.1, yb - 0.2, "Q12 = suma de los meses 1 a 12 = 56.206 m³\n(desde el primer mes con petróleo, R-D1)", fontsize=8.5, color=TR, va="top", weight="bold")

# Fractura
frac = [("161998","2020-12-10","2.708","56","13.604","90.076"),
        ("161998","2026-01-24","1.951","34","8.199","54.817")]
yf = tabla_txt(0.1, 2.75, ["idpozo","inicio","rama (m)","etapas","arena (t)","agua (m³)"], frac,
               [0.75,0.95,0.7,0.6,0.7,0.75], "Fractura (Adjunto IV)", "5062 filas · una por operación de fractura", tach=[1])
ax.text(0.1, yf - 0.15, "Primera fila: fractura antes de producir → se usa.\nSegunda: refractura de 2026, posterior → se descarta (R-F4).",
        fontsize=8.3, color=TEXT, va="top")

# flechas a la fila final
flecha(ax, 3.6, 5.2, 5.35, 4.55); flecha(ax, 4.75, 2.45, 5.35, 3.95)
caja(ax, 5.1, 3.95, 1.4, 0.6, "unión por\nidpozo", fc="white", ec=TR, size=8.5, weight="bold", color=TR)
flecha(ax, 6.5, 4.25, 6.65, 4.25)

# Fila resultado
ax.text(6.7, 5.75, "Tabla pozo × variables", fontsize=10.5, weight="bold", color=TEXT)
ax.text(6.7, 5.5, "1606 filas · una por pozo", fontsize=8.3, color=MUTED)
campos = [("idpozo","161998"),("año","2021 → entrenamiento"),("área","Bajada del Palo Oeste"),
          ("rama","2708 m"),("etapas","56"),("arena","13.604 t (5,0 t/m)"),("agua","90.076 m³"),
          ("presión","12.183 psi"),("Q12 (objetivo)","56.206 m³")]
for i, (k, vv) in enumerate(campos):
    yy = 5.25 - i*0.3
    fc = "#fdeee6" if k.startswith("Q12") else ("#eef2f7" if i % 2 == 0 else "white")
    ax.add_patch(Rectangle((6.7, yy - 0.27), 4.6, 0.28, fc=fc, ec="none"))
    ax.text(6.78, yy - 0.13, k, fontsize=8.5, va="center", color=MUTED)
    ax.text(8.3, yy - 0.13, vv, fontsize=8.8, va="center", color=TEXT, weight="bold" if k.startswith("Q12") else "normal")
ax.text(6.7, 2.4, "Entradas: lo conocido al terminar el pozo.\nObjetivo: Q12, que se conoce un año después.", fontsize=8.3, color=MUTED, va="top")

# Recuadro sigla vs idpozo
ax.add_patch(Rectangle((6.7, 0.35), 5.6, 1.15, fc="#fff8e6", ec="#eda100", lw=1))
ax.text(6.82, 1.38, "¿Por qué idpozo y no sigla?", fontsize=9.5, weight="bold", color=TEXT, va="top")
ax.text(6.82, 1.08, "La sigla nombra la perforación; el idpozo, esa perforación produciendo\nde una formación [inferido de los datos]. 167 siglas tienen más de un idpozo.\nEj.: YPF.Nq.LajE.x-1 = 160930 (Vaca Muerta) y 147635 (Lajas).",
        fontsize=8, color=TEXT, va="top", linespacing=1.3)
guardar(fig, "F02_union_produccion_fractura")
