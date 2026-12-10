import csv
import math

import numpy as np

# PASO 4: ESTIMACIÓN PARA CLAVES REALES (256 BITS)
#
# No se puede atacar una clave de 256 bits de verdad, así que estimo cuánto
# tardaría cada ataque.
#
# ATAQUE CLÁSICO
#   Uso mis tiempos del paso 2 (tiempos_clasicos.csv). El tiempo crece de forma
#   exponencial: tiempo = A * 2^(B * bits). Si hago log2(tiempo), queda una recta:
#       log2(tiempo) = log2(A) + B * bits
#   así que ajusto una recta (np.polyfit) y la alargo hasta 256 bits.
#   En teoría B = 1 para fuerza bruta (2^n) y B = 0,5 para BSGS (2^(n/2)).
#
# ATAQUE CUÁNTICO
#   Mi simulación del paso 3 no sirve para extrapolar (el oráculo es una tabla
#   que no escala), así que uso los recursos que dan los estudios publicados:
#    - Roetteler et al. (2017): para una clave de n bits hacen falta
#          qubits lógicos = 9n + 2*log2(n) + 10
#          puertas Toffoli = 448 * n^3 * log2(n) + 4090 * n^3
#    - Google (Babbush et al., 2026), solo para 256 bits:
#          1200 qubits lógicos y 90 millones de puertas Toffoli
#   Un "qubit lógico" es un qubit sin errores, hecho con muchos qubits físicos
#   (corrección de errores). Cuántos físicos hacen falta por cada lógico depende
#   de lo bueno que sea el hardware. Pruebo dos casos:
#    - Hardware muy bueno (1 error cada 1000 operaciones, el que supone Google):
#      menos de 500.000 físicos para 1200 lógicos, unos 400 físicos por lógico.
#    - Hardware genérico: unos 1000 físicos por lógico (lo normal está entre
#      1000 y 10000, así que esto sigue siendo la parte baja del rango).
#
#   Tiempo = número de puertas Toffoli * tiempo de cada Toffoli.
#   Pruebo dos tipos de ordenador cuántico (supuestos):
#    - Rápido (superconductores, como los de Google o IBM): 1 microsegundo por Toffoli
#    - Lento (iones atrapados o átomos neutros): 1 milisegundo por Toffoli

HARDWARE = {"muy bueno": 400, "genérico": 1000}   # qubits físicos por cada lógico
ORDENADORES = {"rapido": 1e-6, "lento": 1e-3}   # segundos por puerta Toffoli
GOOGLE_2026 = {"qubits_logicos": 1200, "toffoli": 90e6}
EDAD_UNIVERSO = 13.8e9   # años
BLOQUE_BITCOIN = 10 * 60  # segundos (10 minutos)


def leer_tiempos_clasicos(archivo="tiempos_clasicos.csv"):
    datos = {}
    with open(archivo) as f:
        for fila in csv.DictReader(f):
            datos.setdefault(fila["metodo"], []).append((int(fila["bits"]), float(fila["segundos"])))
    return datos


def ajustar(puntos):
    # Recta log2(tiempo) = a + B * bits. Uso solo los tamaños de 14 bits en adelante,
    # porque con claves muy pequeñas el tiempo es tan corto que casi todo es "ruido".
    bits = np.array([b for b, s in puntos if b >= 14])
    log_tiempo = np.log2([s for b, s in puntos if b >= 14])
    B, a = np.polyfit(bits, log_tiempo, 1)
    return a, B


def tiempo_clasico(a, B, bits):
    return 2 ** (a + B * bits)


def recursos_cuanticos(n):
    qubits = 9 * n + 2 * math.ceil(math.log2(n)) + 10
    toffoli = 448 * n ** 3 * math.log2(n) + 4090 * n ** 3
    return qubits, toffoli


def legible(segundos):
    # Pasa segundos a la unidad más cómoda.
    if segundos < 60:
        return f"{segundos:.2g} segundos"
    if segundos < 3600:
        return f"{segundos / 60:.2g} minutos"
    if segundos < 86400:
        return f"{segundos / 3600:.2g} horas"
    años = segundos / (365.25 * 86400)
    if años < 1:
        dias = segundos / 86400
        return f"{dias:.2g} día" if round(dias, 1) == 1 else f"{dias:.2g} días"
    if años < 1e6:
        return f"{años:.2g} años"
    return f"{años:.1e} años ({años / EDAD_UNIVERSO:.1e} veces la edad del universo)"


if __name__ == "__main__":
    datos = leer_tiempos_clasicos()
    ajustes = {metodo: ajustar(puntos) for metodo, puntos in datos.items()}

    print("===== ATAQUE CLÁSICO (ajuste de mis tiempos del paso 2)")
    for metodo, (a, B) in ajustes.items():
        print(f"{metodo:13s}: el tiempo crece como 2^({B:.2f} * bits)")

    print("\n===== RESULTADO PARA UNA CLAVE REAL DE 256 BITS")
    for metodo, (a, B) in ajustes.items():
        print(f"Clásico {metodo:13s}: {legible(tiempo_clasico(a, B, 256))}")

    qubits, toffoli = recursos_cuanticos(256)
    print(f"\nCuántico según Roetteler (2017): {qubits} qubits lógicos, {toffoli:.2e} puertas Toffoli")
    for hardware, por_logico in HARDWARE.items():
        print(f"   qubits físicos con hardware {hardware:9s}: ~{qubits * por_logico:,}")
    for nombre, t in ORDENADORES.items():
        print(f"   ordenador {nombre:6s}: {legible(toffoli * t)}")

    g = GOOGLE_2026
    print(f"\nCuántico según Google (2026): {g['qubits_logicos']} qubits lógicos, {g['toffoli']:.2e} puertas Toffoli")
    for hardware, por_logico in HARDWARE.items():
        print(f"   qubits físicos con hardware {hardware:9s}: ~{g['qubits_logicos'] * por_logico:,}")
    for nombre, t in ORDENADORES.items():
        segundos = g["toffoli"] * t
        cabe = "SÍ" if segundos < BLOQUE_BITCOIN else "NO"
        print(f"   ordenador {nombre:6s}: {legible(segundos)}  -> ¿en menos de 10 minutos? {cabe}")

    # Guardo las estimaciones de 8 a 256 bits para la gráfica del paso 5.
    with open("estimaciones.csv", "w", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(["bits", "ataque", "segundos"])
        for bits in range(8, 257, 8):
            for metodo, (a, B) in ajustes.items():
                escritor.writerow([bits, f"clasico_{metodo}", tiempo_clasico(a, B, bits)])
            _, toffoli = recursos_cuanticos(bits)
            for nombre, t in ORDENADORES.items():
                escritor.writerow([bits, f"cuantico_{nombre}", toffoli * t])
        for nombre, t in ORDENADORES.items():
            escritor.writerow([256, f"google2026_{nombre}", g["toffoli"] * t])
    print("\nEstimaciones guardadas en estimaciones.csv")
