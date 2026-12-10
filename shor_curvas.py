import csv
import random
import time
from collections import Counter

import numpy as np
from pyquil import Program, get_qc
from pyquil.gates import H, CPHASE, SWAP, MEASURE
from pyquil.noise import damping_kraus_map, append_kraus_to_gate
from pyquil.quilbase import DefPermutationGate

from cartera import suma, multiplicar

# PASO 3: ATAQUE CUÁNTICO CON SHOR
#
# Es el mismo algoritmo de mi práctica de la S09, pero en vez de factorizar un
# número saca la clave privada de una cartera.
#
# Problema: conozco G y la clave pública Q = k * G. Quiero k.
#
# Idea: uso la función f(a, b) = a * G + b * Q. Como Q = k * G,
#     f(a, b) = (a + b * k) * G
# así que f se repite con un "periodo" que depende de k. Igual que en la S09
# buscaba el periodo de a^x mod N, aquí busco el periodo de f, y de él sale k.
#
# Pasos del circuito (muy parecidos a la S09):
#  1. Dos registros de contar, a y b, de t qubits cada uno, en superposición con H.
#  2. Un oráculo calcula f(a, b) en un tercer registro de t qubits. Como en la S09,
#     lo hago con una puerta de permutación: |a, b, y> -> |a, b, y XOR f(a, b)>.
#  3. QFT inversa a cada registro de contar (la misma función que en la S09).
#  4. Mido a y b y obtengo dos números (u, v). La teoría dice que cumplen
#         v = k * u   (mod n)
#     así que si u es impar, k = v * u^(-1) mod n. Compruebo k con k * G == Q.
#
# Uso curvas y^2 = x^3 + 7 donde G genera n = 2^t puntos. Así la QFT de t qubits
# encaja exacta (como en el ejemplo de N = 15 de la S09) y la clave tiene t bits.
# Qubits necesarios: 3 * t.
#   t = 3: clave de 3 bits,  9 qubits
#   t = 4: clave de 4 bits, 12 qubits
#   t = 5: clave de 5 bits, 15 qubits (demasiado grande para el QVM)
CURVAS = {
    3: (23, (6, 4)),
    4: (47, (23, 1)),
    5: (191, (52, 82)),
}


def qft_inversa(qubits):
    # La misma de mi práctica de la S09.
    prog = Program()
    n = len(qubits)
    for i in range(n // 2):
        prog += SWAP(qubits[i], qubits[n - 1 - i])
    for j in reversed(range(n)):
        for k in reversed(range(j + 1, n)):
            prog += CPHASE(-np.pi / 2 ** (k - j), qubits[k], qubits[j])
        prog += H(qubits[j])
    return prog


def tabla_oraculo(G, Q, p, t):
    # Los puntos de la curva no son números, así que a cada punto le doy un número
    # (su posición en una lista ordenada). Así caben en el registro de t qubits.
    n = 2 ** t
    puntos = [multiplicar(i, G, p) for i in range(n)]
    lista = [None] + sorted(P for P in puntos if P is not None)
    numero = {P: i for i, P in enumerate(lista)}

    # Igual que en la S09: el estado (a, b, y) pasa a (a, b, y XOR f(a, b)).
    # El primer qubit es el de más peso, así que el índice es (a << 2t) | (b << t) | y.
    permutacion = [0] * 2 ** (3 * t)
    for a in range(n):
        for b in range(n):
            f = numero[suma(multiplicar(a, G, p), multiplicar(b, Q, p), p)]
            for y in range(n):
                permutacion[(a << 2 * t) | (b << t) | y] = (a << 2 * t) | (b << t) | (y ^ f)
    return permutacion


def sacar_clave(u, v, t):
    # De la medida (u, v) sale la clave si u es impar (si no, no tiene inverso mod 2^t).
    n = 2 ** t
    if u % 2 == 0:
        return None
    return v * pow(u, -1, n) % n


def añadir_ruido(prog, qubits, gamma, lectura):
    # Ruido como en la práctica S07:
    #  - amortiguamiento de amplitud en cada puerta H (el qubit tiende a caer a |0>)
    #  - errores de lectura en las medidas
    matriz_h = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
    kraus_h = append_kraus_to_gate(damping_kraus_map(p=gamma), matriz_h)
    for q in qubits:
        prog.define_noisy_gate("H", [q], kraus_h)
        prog.define_noisy_readout(q, p00=lectura, p11=lectura)


def shor_curva(t, k=None, shots=100, ruido=None):
    p, G = CURVAS[t]
    n = 2 ** t
    if k is None:
        k = random.randint(1, n - 1)
    Q = multiplicar(k, G, p)
    print(f"\n===== Clave de {t} bits ({3 * t} qubits), curva p = {p}, G = {G}")
    print(f"Clave pública Q = {Q}   (la clave privada secreta es k = {k})")

    a = list(range(t))
    b = list(range(t, 2 * t))
    definicion = DefPermutationGate("UF", tabla_oraculo(G, Q, p, t))
    UF = definicion.get_constructor()

    prog = Program(definicion)
    ro = prog.declare("ro", "BIT", 2 * t)
    if ruido is not None:
        añadir_ruido(prog, a + b, *ruido)
    prog += [H(q) for q in a + b]
    prog += UF(*range(3 * t))
    prog += qft_inversa(a)
    prog += qft_inversa(b)
    prog += [MEASURE(q, ro[q]) for q in a + b]
    prog.wrap_in_numshots_loop(shots)

    # Sin qc.compile, como en la S07, para que no se pierda el ruido.
    qc = get_qc(f"{3 * t}q-qvm", execution_timeout=3600)
    inicio = time.perf_counter()
    bits = qc.run(prog).get_register_map().get("ro")
    segundos = time.perf_counter() - inicio

    aciertos = 0
    candidatos = Counter()
    for fila in bits:
        u = int("".join(map(str, fila[:t])), 2)
        v = int("".join(map(str, fila[t:])), 2)
        candidato = sacar_clave(u, v, t)
        if candidato is not None:
            candidatos[candidato] += 1
            if multiplicar(candidato, G, p) == Q:
                aciertos += 1

    print("Claves candidatas más frecuentes:", candidatos.most_common(3))
    encontrada = candidatos.most_common(1)[0][0] if candidatos else None
    print(f"Clave encontrada: {encontrada}  ->  ¿correcta? {encontrada == k}")
    print(f"Medidas que dan la clave correcta: {aciertos} de {shots} ({100 * aciertos / shots:.0f} %)")
    print(f"Tiempo en el QVM: {segundos:.1f} s")
    return [t, 3 * t, "sí" if ruido else "no", shots, aciertos, round(segundos, 2), encontrada == k]


if __name__ == "__main__":
    # Ruido: gamma = 0.05 en cada H y un 3 % de errores de lectura.
    RUIDO = (0.05, 0.97)

    # Pruebas a hacer: (bits de la clave, ruido, número de medidas).
    # Con 4 bits (12 qubits) el QVM tarda unos 3-4 s por medida sin ruido y mucho
    # más con ruido, así que ahí hago menos medidas.
    # Con 5 bits (15 qubits) el oráculo es demasiado grande para el QVM.
    PRUEBAS = [
        (3, None, 100),
        (3, RUIDO, 100),
        (4, None, 30),
        (4, RUIDO, 10),
    ]

    # Guardo cada resultado nada más terminar, para no perderlo si el QVM falla.
    with open("resultados_shor.csv", "w", newline="") as f:
        csv.writer(f).writerow(["bits", "qubits", "ruido", "shots", "aciertos", "segundos", "clave_correcta"])
    for t, ruido, shots in PRUEBAS:
        try:
            fila = shor_curva(t, shots=shots, ruido=ruido)
        except Exception as error:
            print("Esta prueba ha fallado:", error)
            continue
        with open("resultados_shor.csv", "a", newline="") as f:
            csv.writer(f).writerow(fila)
    print("\nResultados guardados en resultados_shor.csv")
