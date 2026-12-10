import csv

from shor_curvas import shor_curva

# Repite solo la prueba de 4 bits (12 qubits) con ruido, pero con 30 medidas
# en vez de 10, para ver si con más medidas la clave correcta acaba ganando.
# El resultado se AÑADE al final de resultados_shor.csv (no borra los anteriores).

RUIDO = (0.05, 0.97)   # el mismo ruido que en shor_curvas.py

fila = shor_curva(4, shots=30, ruido=RUIDO)

with open("resultados_shor.csv", "a", newline="") as f:
    csv.writer(f).writerow(fila)
print("\nResultado añadido al final de resultados_shor.csv")
