import hashlib
import random

# PASO 1: CARTERA VIRTUAL TIPO BITCOIN
#
# Bitcoin usa la curva elíptica y^2 = x^3 + 7 con un número primo p enorme
# (de 256 bits). Aquí uso la misma fórmula, pero con un p pequeño, para poder
# atacarla después.
#
# Cómo funciona una cartera:
#  - La clave privada es un número secreto k.
#  - La clave pública es el punto Q = k * G, donde G es un punto fijo de la curva
#    que conoce todo el mundo. "k * G" significa sumar G consigo mismo k veces.
#  - La dirección es un resumen (hash) de la clave pública, como en Bitcoin.
#  - Para gastar dinero, el dueño firma la transacción con su clave privada.
#    Cualquiera puede comprobar la firma usando solo la clave pública.
#
# Calcular Q a partir de k es rápido. Sacar k a partir de Q es el problema
# difícil (ECDLP), y es lo que intentarán los dos ataques del proyecto.
#
# Los puntos son tuplas (x, y). El "punto del infinito" (el cero de la curva)
# lo represento con None.


def suma(P, Q, p):
    # Suma de dos puntos de la curva y^2 = x^3 + 7 (mod p).
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None  # P + (-P) = infinito
    if P == Q:
        pendiente = 3 * x1 * x1 * pow(2 * y1, -1, p) % p  # tangente
    else:
        pendiente = (y2 - y1) * pow(x2 - x1, -1, p) % p  # recta que une P y Q
    x3 = (pendiente * pendiente - x1 - x2) % p
    y3 = (pendiente * (x1 - x3) - y1) % p
    return (x3, y3)


def multiplicar(k, P, p):
    # Calcula k * P. En vez de sumar P k veces, voy doblando P y sumo solo
    # cuando el bit de k vale 1. Así funciona rápido aunque k sea muy grande.
    resultado = None
    while k > 0:
        if k % 2 == 1:
            resultado = suma(resultado, P, p)
        P = suma(P, P, p)
        k = k // 2
    return resultado


def esta_en_la_curva(P, p):
    if P is None:
        return True
    x, y = P
    return (y * y - x ** 3 - 7) % p == 0


# Curva de ejemplo para la cartera: p de 16 bits.
# G tiene orden n = 41017 (un número primo), es decir, n * G = infinito.
# Las claves privadas van de 1 a n - 1.
P_CARTERA = 40867
G_CARTERA = (2, 10862)
N_CARTERA = 41017


def crear_cartera(p=P_CARTERA, G=G_CARTERA, n=N_CARTERA):
    privada = random.randint(1, n - 1)
    publica = multiplicar(privada, G, p)
    return privada, publica


def direccion(publica):
    # En Bitcoin la dirección es un hash de la clave pública. Uso SHA-256 y me
    # quedo con los primeros 20 caracteres.
    texto = f"{publica[0]},{publica[1]}"
    return hashlib.sha256(texto.encode()).hexdigest()[:20]


def resumen(mensaje, n):
    # Convierte el texto de la transacción en un número menor que n.
    return int(hashlib.sha256(mensaje.encode()).hexdigest(), 16) % n


def firmar(mensaje, privada, p=P_CARTERA, G=G_CARTERA, n=N_CARTERA):
    # Firma ECDSA, la misma que usa Bitcoin.
    z = resumen(mensaje, n)
    while True:
        aleatorio = random.randint(1, n - 1)  # número de un solo uso
        r = multiplicar(aleatorio, G, p)[0] % n
        s = pow(aleatorio, -1, n) * (z + r * privada) % n
        if r != 0 and s != 0:
            return (r, s)


def verificar(mensaje, firma, publica, p=P_CARTERA, G=G_CARTERA, n=N_CARTERA):
    # Comprueba la firma usando solo la clave pública.
    r, s = firma
    if not (1 <= r < n and 1 <= s < n):
        return False
    z = resumen(mensaje, n)
    s_inv = pow(s, -1, n)
    punto = suma(multiplicar(z * s_inv % n, G, p), multiplicar(r * s_inv % n, publica, p), p)
    return punto is not None and punto[0] % n == r


if __name__ == "__main__":
    print("Curva: y^2 = x^3 + 7 (mod", P_CARTERA, ")")
    print("G =", G_CARTERA, "  orden n =", N_CARTERA)
    print("¿G está en la curva?", esta_en_la_curva(G_CARTERA, P_CARTERA))
    print("¿n * G es el infinito?", multiplicar(N_CARTERA, G_CARTERA, P_CARTERA) is None)

    privada, publica = crear_cartera()
    print("\n===== Cartera de Miguel")
    print("Clave privada (secreta):", privada)
    print("Clave pública:", publica)
    print("Dirección:", direccion(publica))

    transaccion = "Miguel envía 0,5 BTC a Ana"
    firma = firmar(transaccion, privada)
    print("\nTransacción:", transaccion)
    print("Firma (r, s):", firma)
    print("¿Firma válida?", verificar(transaccion, firma, publica))
    print("¿Y si alguien cambia la cantidad?",
          verificar("Miguel envía 5 BTC a Ana", firma, publica))

    # Prueba del OE1: 100 transacciones firmadas con carteras distintas.
    correctas = 0
    for i in range(100):
        priv, pub = crear_cartera()
        mensaje = f"Transacción de prueba {i}"
        if verificar(mensaje, firmar(mensaje, priv), pub):
            correctas += 1
    print(f"\nPrueba OE1: {correctas} de 100 firmas verificadas ({correctas} %)")
