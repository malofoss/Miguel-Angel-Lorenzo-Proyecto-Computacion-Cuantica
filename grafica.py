import csv

import matplotlib.pyplot as plt

# PASO 5: GRÁFICA COMPARATIVA
#
# Junta en una sola gráfica:
#  - mis tiempos medidos del ataque clásico (tiempos_clasicos.csv, paso 2)
#  - las estimaciones de 8 a 256 bits (estimaciones.csv, paso 4)
# El eje vertical va en escala logarítmica, porque los tiempos van de
# microsegundos a mucho más que la edad del universo.
# Las líneas horizontales grises marcan tiempos de referencia; la de 10 minutos
# es el tiempo de confirmación de un bloque de Bitcoin (OE5).

AÑO = 365.25 * 86400
# (segundos, texto, posición x del texto, texto encima o debajo de la línea)
REFERENCIAS = [
    (600, "10 minutos (bloque de Bitcoin)", 100, "debajo"),
    (AÑO, "1 año", 10, "encima"),
    (13.8e9 * AÑO, "edad del universo", 10, "encima"),
]

# (nombre en el csv, etiqueta corta, etiqueta de la leyenda, color, marcador)
ATAQUES = [
    ("clasico_fuerza_bruta", "Fuerza bruta", "Clásico: fuerza bruta", "#257de0", "o"),
    ("clasico_bsgs", "BSGS", "Clásico: BSGS", "#f47230", "s"),
    ("cuantico_lento", "Cuántico lento", "Cuántico lento (1 ms por Toffoli)", "#f2a600", "D"),
    ("cuantico_rapido", "Cuántico rápido", "Cuántico rápido (1 µs por Toffoli)", "#00b894", "^"),
]
TINTA = "#1f1f1f"
TINTA_SECUNDARIA = "#6b6b6b"
REJILLA = "#e6e6e6"


def leer(archivo, columna_clave):
    datos = {}
    with open(archivo) as f:
        for fila in csv.DictReader(f):
            datos.setdefault(fila[columna_clave], []).append((int(fila["bits"]), float(fila["segundos"])))
    return datos


medidos = leer("tiempos_clasicos.csv", "metodo")
estimados = leer("estimaciones.csv", "ataque")

fig, ax = plt.subplots(figsize=(9, 5.5), dpi=200)

# Líneas de referencia (gris, detrás de todo)
for segundos, texto, x, lado in REFERENCIAS:
    destacada = segundos == 600
    ax.axhline(segundos, color="#9c9c9c" if destacada else "#d0d0d0",
               lw=1.2 if destacada else 1, ls="--" if destacada else "-", zorder=1)
    ax.text(x, segundos * (1.8 if lado == "encima" else 0.55), texto, fontsize=8,
            color=TINTA if destacada else TINTA_SECUNDARIA,
            va="bottom" if lado == "encima" else "top", zorder=2)

for clave, etiqueta, leyenda, color, marcador in ATAQUES:
    puntos = sorted(estimados[clave])
    bits = [b for b, s in puntos]
    seg = [s for b, s in puntos]
    # Estimación: línea discontinua
    ax.plot(bits, seg, color=color, lw=2, ls="--" if clave.startswith("clasico") else "-",
            zorder=3, label=leyenda)
    # Etiqueta directa al final de la línea
    ax.annotate(etiqueta, (bits[-1], seg[-1]), xytext=(14, 0), textcoords="offset points",
                fontsize=8, color=TINTA, va="center")

# Tiempos medidos de verdad (puntos sólidos)
for metodo, clave in [("fuerza_bruta", "clasico_fuerza_bruta"), ("bsgs", "clasico_bsgs")]:
    color = next(c for k, _, _, c, _ in ATAQUES if k == clave)
    marcador = next(m for k, _, _, _, m in ATAQUES if k == clave)
    puntos = sorted(medidos[metodo])
    ax.plot([b for b, s in puntos], [s for b, s in puntos], marcador, color=color, ms=5,
            markeredgecolor="white", markeredgewidth=0.8, zorder=4)

# Estimaciones de Google 2026 a 256 bits (estrellas)
for clave, color in [("google2026_rapido", "#00b894"), ("google2026_lento", "#f2a600")]:
    b, s = estimados[clave][0]
    ax.plot(b, s, "*", color=color, ms=13, markeredgecolor=TINTA, markeredgewidth=0.6, zorder=5, clip_on=False)
b, s = estimados["google2026_rapido"][0]
ax.annotate("Google 2026: 1,5 min (rápido)\ny 1 día (lento)", (b, s), xytext=(-10, -8),
            textcoords="offset points", fontsize=8, color=TINTA, ha="right", va="top")

ax.set_yscale("log")
ax.set_xlim(0, 256)
ax.set_xticks([8, 32, 64, 96, 128, 160, 192, 224, 256])
ax.set_xlabel("Tamaño de la clave privada (bits)", color=TINTA)
ax.set_ylabel("Tiempo para sacar la clave (segundos, escala log)", color=TINTA)
ax.set_title("Tiempo para sacar la clave privada de una cartera según su tamaño",
             loc="left", fontsize=12, color=TINTA, pad=36)
ax.text(0, 1.02, "Puntos: tiempos medidos en mi ordenador. Líneas discontinuas: extrapolación del ajuste. "
        "Líneas continuas: estimación con\nRoetteler et al. (2017). Estrellas: Google (2026). "
        "Bitcoin usa claves de 256 bits.",
        transform=ax.transAxes, fontsize=7.5, color=TINTA_SECUNDARIA, va="bottom")
for lado in ["top", "right"]:
    ax.spines[lado].set_visible(False)
for lado in ["left", "bottom"]:
    ax.spines[lado].set_color("#bdbdbd")
ax.tick_params(colors=TINTA_SECUNDARIA, labelsize=8)
ax.set_ylim(1e-6, 1e80)
ax.legend(loc="upper left", fontsize=8, frameon=False)

fig.tight_layout()
fig.subplots_adjust(right=0.87)
fig.savefig("grafica_comparativa.png")
print("Gráfica guardada en grafica_comparativa.png")
