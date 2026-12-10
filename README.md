# ¿Puede un ordenador cuántico vaciar una cartera de Bitcoin?

Proyecto final de la asignatura **Computación Cuántica y Natural**.
Universidad Intercontinental de la Empresa (UIE), Vigo.

- **Autor:** Miguel Ángel Lorenzo Fossati
- **Profesor:** Yago González Rozas

## De qué trata

Bitcoin protege cada cartera con una clave privada. La clave pública se calcula a partir de ella con una curva elíptica (secp256k1). Sacar la clave privada a partir de la pública es imposible para un ordenador normal, pero el algoritmo de Shor podría hacerlo en un ordenador cuántico.

En este proyecto:

1. Creo una cartera de juguete que funciona como la de Bitcoin, pero con claves pequeñas.
2. La ataco con un ordenador normal (fuerza bruta y baby-step giant-step) y mido los tiempos.
3. La ataco con el algoritmo de Shor en el simulador QVM de PyQuil, con y sin ruido.
4. Estimo cuánto tardaría cada ataque con una clave real de 256 bits.
5. Comparo los dos ataques en una gráfica.

## Archivos

| Archivo | Qué hace |
|---|---|
| `cartera.py` | Cartera virtual: curva, claves, dirección, firma y verificación (ECDSA). |
| `ataque_clasico.py` | Fuerza bruta y baby-step giant-step. Mide los tiempos y genera `tiempos_clasicos.csv`. |
| `shor_curvas.py` | Algoritmo de Shor para el logaritmo discreto en curvas pequeñas (3 y 4 bits), con y sin ruido. Genera `resultados_shor.csv`. |
| `prueba_ruido_4bits.py` | Prueba extra: clave de 4 bits con ruido y 30 medidas. |
| `estimacion.py` | Estimación para claves de 256 bits. Genera `estimaciones.csv`. |
| `grafica.py` | Gráfica comparativa. Genera `grafica_comparativa.png`. |
| `notas_memoria.md` | Notas de cada paso del proyecto. |

## Cómo ejecutarlo

Hace falta Python con `numpy`, `matplotlib` y `pyquil`:

```bash
pip install numpy matplotlib pyquil
```

Para el ataque cuántico, el simulador QVM tiene que estar arrancado en otra terminal:

```bash
qvm -S
```

Orden recomendado:

```bash
python cartera.py
python ataque_clasico.py
python shor_curvas.py
python prueba_ruido_4bits.py
python estimacion.py
python grafica.py
```

## Resultados principales

- **Cartera:** 100 de 100 firmas de prueba verificadas.
- **Ataque clásico:** la fuerza bruta crece como 2^(1,06·n) y BSGS como 2^(0,55·n), muy cerca de la teoría.
- **Shor en el simulador:** sin ruido acierta en el 48–63 % de las medidas. Con ruido acierta menos y necesita más medidas.
- **Clave real de 256 bits:**
  - Ordenador normal (BSGS): unos 10²⁸ años.
  - Ordenador cuántico, según Google (2026): 1,5 minutos en uno rápido y un día en uno lento.
  - Ordenador cuántico, según Roetteler et al. (2017): 1,5 días en uno rápido y 4 años en uno lento.

![Gráfica comparativa](grafica_comparativa.png)
