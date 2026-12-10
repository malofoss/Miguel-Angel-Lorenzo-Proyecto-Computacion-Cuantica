import csv
import math
import random
import time

from cartera import suma, multiplicar, esta_en_la_curva

# PASO 2: ATAQUE CLÁSICO
#
# El atacante conoce la curva, el punto G y la clave pública Q = k * G.
# Quiere sacar la clave privada k (el problema ECDLP).
#
# Pruebo dos métodos:
#  1. Fuerza bruta: probar k = 1, 2, 3, ... hasta que k * G sea igual a Q.
#     Si la clave tiene n bits, hay que probar hasta 2^n valores.
#  2. Baby-step giant-step (BSGS): el método clásico "listo".
#     Escribo k = i * m + j, con m = raíz de n más o menos.
#       - Pasos de bebé: guardo en un diccionario los puntos j * G (j = 0 ... m-1).
#       - Pasos de gigante: voy restando m * G a Q (Q, Q - mG, Q - 2mG, ...) y
#         miro si el resultado está en el diccionario. Si Q - i*m*G = j*G,
#         entonces k = i * m + j.
#     Solo hacen falta unos 2 * raíz(2^n) = 2 * 2^(n/2) pasos. Es el mismo coste
#     que Pollard rho, el que se suele usar contra Bitcoin, pero más fácil de entender.
#
# Para cada tamaño de clave creo una curva y^2 = x^3 + 7 donde la clave privada
# tiene ese número de bits, mido cuánto tarda cada método y guardo los tiempos en
# tiempos_clasicos.csv para los pasos 4 y 5.


def es_primo(n):
    # Test de Fermat con varias bases: muy rápido y suficiente para este proyecto.
    if n < 2:
        return False
    for base in [2, 3, 5, 7, 11, 13]:
        if n == base:
            return True
        if pow(base, n - 1, n) != 1:
            return False
    return True


def crear_curva(bits):
    # Quiero una curva donde la clave privada tenga exactamente "bits" bits.
    # Truco: si p = 12 * q - 1, la curva y^2 = x^3 + 7 tiene exactamente p + 1 = 12 * q
    # puntos. Si q es primo, el punto G = 12 * P (con P cualquier punto) genera q puntos,
    # así que las claves privadas van de 1 a q - 1 y tienen "bits" bits.
    # Además, como p % 4 == 3, la raíz cuadrada módulo p es fácil: y = r^((p+1)/4).
    q = 2 ** (bits - 1) + 1
    while not (es_primo(q) and es_primo(12 * q - 1)):
        q += 1
    p = 12 * q - 1
    x = 1
    while True:
        r = (x ** 3 + 7) % p
        y = pow(r, (p + 1) // 4, p)
        if y * y % p == r:
            G = multiplicar(12, (x, y), p)
            if G is not None:
                return p, G, q
        x += 1


def restar(P, Q, p):
    # P - Q = P + (-Q), y -Q es el mismo punto con la y cambiada de signo.
    if Q is None:
        return P
    return suma(P, (Q[0], (-Q[1]) % p), p)


def fuerza_bruta(G, Q, p, n):
    k = 1
    punto = G
    while punto != Q:
        punto = suma(punto, G, p)
        k += 1
    return k


def bsgs(G, Q, p, n):
    # n = número de puntos que genera G. Basta con m = raíz de n.
    m = math.isqrt(n) + 1

    # Pasos de bebé: j * G para j = 0 ... m-1
    tabla = {}
    punto = None
    for j in range(m):
        if punto not in tabla:
            tabla[punto] = j
        punto = suma(punto, G, p)

    # Pasos de gigante: Q - i * (m * G)
    salto = multiplicar(m, G, p)
    punto = Q
    for i in range(m + 1):
        if punto in tabla:
            return i * m + tabla[punto]
        punto = restar(punto, salto, p)
    return None


def medir(metodo, G, Q, p, n):
    inicio = time.perf_counter()
    k = metodo(G, Q, p, n)
    segundos = time.perf_counter() - inicio
    # Compruebo que la clave encontrada es correcta: k * G tiene que dar Q.
    correcta = multiplicar(k, G, p) == Q
    return k, segundos, correcta


if __name__ == "__main__":
    REPETICIONES = 5               # claves distintas por cada tamaño, para hacer la media
    BITS_FUERZA_BRUTA = range(8, 23, 2)   # a partir de ~22 bits la fuerza bruta tarda demasiado
    BITS_BSGS = range(8, 41, 2)

    resultados = []
    for bits in sorted(set(BITS_FUERZA_BRUTA) | set(BITS_BSGS)):
        p, G, n = crear_curva(bits)
        assert esta_en_la_curva(G, p)
        for metodo, nombre, tamaños in [(fuerza_bruta, "fuerza_bruta", BITS_FUERZA_BRUTA),
                                        (bsgs, "bsgs", BITS_BSGS)]:
            if bits not in tamaños:
                continue
            tiempos = []
            for _ in range(REPETICIONES):
                privada = random.randint(1, n - 1)
                publica = multiplicar(privada, G, p)
                k, segundos, correcta = medir(metodo, G, publica, p, n)
                if not correcta:
                    print("¡Error! La clave encontrada no es correcta")
                tiempos.append(segundos)
            media = sum(tiempos) / len(tiempos)
            resultados.append((nombre, bits, media))
            print(f"{nombre:13s} clave de {bits:2d} bits: {media:.5f} s de media")

    with open("tiempos_clasicos.csv", "w", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(["metodo", "bits", "segundos"])
        escritor.writerows(resultados)
    print("\nTiempos guardados en tiempos_clasicos.csv")
