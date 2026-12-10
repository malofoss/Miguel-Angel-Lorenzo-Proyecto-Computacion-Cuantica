# Notas para la memoria del proyecto

## Paso 2: ataque clásico

- Se usa baby-step giant-step (BSGS) en vez de Pollard rho. Tienen el mismo coste (unos 2^(n/2) pasos), pero BSGS es más fácil de programar y explicar. En la memoria, añadir una frase: Pollard rho tarda lo mismo pero gasta mucha menos memoria, y por eso es el que se usa en la práctica contra Bitcoin.
- Las curvas del ataque clásico usan p = 12·q − 1, con q primo. Así la curva tiene exactamente 12·q puntos y la clave privada tiene justo los bits indicados. Son un tipo especial de curva de la misma familia (y² = x³ + 7), válidas para medir los ataques.
- Resultado: con fuerza bruta el tiempo se multiplica por unos 4 cada 2 bits (crece como 2^n). Con BSGS, por unos 2 cada 2 bits (crece como 2^(n/2)).

## Paso 3: ataque cuántico (Shor)

- Es el algoritmo de la práctica S09 adaptado: en vez de buscar el periodo de a^x mod N, busca el "periodo" de f(a, b) = a·G + b·Q = (a + b·k)·G.
- Usa dos registros de contar (a y b), un registro para f, el oráculo como puerta de permutación (como en la S09) y la QFT inversa de la S09 en cada registro.
- De cada medida (u, v) sale la clave con k = v · u⁻¹ mod 2^t, si u es impar. Por eso, en teoría, acierta en la mitad de las medidas: cumple el OE3 (≥ 50 %).
- Curvas con G de 2^t puntos (p = 23, 47 y 191), para que la QFT de t qubits encaje exacta. Qubits = 3·t: 9 qubits para 3 bits, 12 para 4 bits y 15 para 5 bits.
- Simplificación (ya prevista en el resumen): el oráculo se construye con una tabla calculada en Python. Sirve para claves pequeñas, pero no escala.
- Ruido como en la S07: amortiguamiento de amplitud en las puertas H y errores de lectura, ejecutando sin qc.compile.
- Resultados (primera ejecución en el QVM, 10/12/2026):
    - 3 bits (9 qubits) sin ruido: 52 % de medidas correctas, 2,7 s. Clave correcta.
    - 3 bits (9 qubits) con ruido: 39 % de medidas correctas, 2,8 s. Clave correcta, pero aparecen candidatas falsas (5 y 3) por el ruido.
    - 4 bits (12 qubits) sin ruido: 50 % de medidas correctas, 350 s. Clave correcta.
    - 4 bits con ruido: el QVM dejó de responder (demasiado pesado).
- Conclusión para la memoria: de 9 a 12 qubits el tiempo se multiplicó por más de 100. Simular un ordenador cuántico en un ordenador normal crece de forma exponencial, por eso solo se llega a claves de 3-4 bits (el OE3 decía 4-6 bits: se cumple con 4 bits; 5 bits ya no cabe en el QVM).
- Resultados definitivos (segunda ejecución, 10/12/2026, guardados en resultados_shor.csv):
    - 3 bits (9 qubits) sin ruido, 100 medidas: 48 % correctas, 3,5 s. Clave correcta (k = 6).
    - 3 bits (9 qubits) con ruido, 100 medidas: 41 % correctas, 3,6 s. Clave correcta (k = 4), con algunas candidatas falsas (0 y 5).
    - 4 bits (12 qubits) sin ruido, 30 medidas: 63 % correctas, 131,8 s. Clave correcta (k = 11).
    - 4 bits (12 qubits) con ruido, 10 medidas: 20 % correctas, 40,9 s. FALLA: empate entre 7 y 11 (2 votos cada uno) y elige 7.
- Conclusión: sin ruido Shor acierta en torno al 50 % de las medidas, como dice la teoría. Con ruido baja el acierto, y con 12 qubits el circuito tiene más puertas, así que se acumula más ruido; con pocas medidas ya no se distingue la clave. Por eso los ordenadores cuánticos reales necesitan corrección de errores (miles de qubits físicos por cada qubit lógico), que es justo lo que se estima en el paso 4.
- Prueba extra (prueba_ruido_4bits.py): 4 bits (12 qubits) con ruido y 30 medidas: 23 % correctas, 132,6 s. Clave correcta (k = 4), aunque con candidatas falsas (12 y 0). Conclusión: con ruido hacen falta más medidas para que la clave correcta destaque; con 10 medidas falló y con 30 acertó.
- Sobre el ruido: se usa el modelo de la S07 (define_noisy_gate con damping_kraus_map en las H + define_noisy_readout, sin qc.compile). No se usa add_decoherence_noise (ejercicio B de la S07) porque obliga a compilar el oráculo de 12 qubits con quilc, que es demasiado grande.

## Paso 4: estimación para claves reales (256 bits)

- Clásico: ajuste de una recta a log2(tiempo) frente a bits (np.polyfit) con mis tiempos del paso 2, desde 14 bits. Sale tiempo ~ 2^(1,06·bits) en fuerza bruta (teoría: 2^n) y 2^(0,55·bits) en BSGS (teoría: 2^(n/2)). Confirma la teoría.
- Clásico a 256 bits: fuerza bruta ~4·10^67 años; BSGS ~7·10^28 años (unas 5·10^18 veces la edad del universo).
- Cuántico: no se extrapola desde la simulación (el oráculo es una tabla que no escala); se usan los recursos publicados:
    - Roetteler et al. (2017): qubits lógicos = 9n + 2·log2(n) + 10; Toffoli = 448·n³·log2(n) + 4090·n³. Para 256 bits: 2330 qubits lógicos, 1,29·10^11 Toffoli.
    - Google / Babbush et al. (2026): ≤ 1200 qubits lógicos y ≤ 90 millones de Toffoli (o ≤ 1450 y ≤ 70 millones). Según el artículo, en superconductores con error 10^-3 tardaría minutos con menos de medio millón de qubits físicos.
- Supuestos: 400 qubits físicos por cada lógico (sale de los datos de Google: 1200 lógicos → <500.000 físicos); ordenador rápido (superconductores) 1 µs por Toffoli; ordenador lento (iones / átomos neutros) 1 ms por Toffoli.
- Resultados a 256 bits:
    - Roetteler: rápido ~1,5 días; lento ~4 años. ~932.000 qubits físicos.
    - Google 2026: rápido ~1,5 minutos (SÍ cabe en los 10 minutos de un bloque); lento ~1 día (NO cabe). ~480.000 qubits físicos.
- Punto de cruce: el ordenador cuántico rápido gana a BSGS a partir de unos 56 bits.
- Nota: el artículo de Google se publicó después en PRX Quantum 7, 031001 (agosto 2026); se puede citar así en la bibliografía.
- Nota técnica: en resultados_shor.csv la palabra "sí" sale con un carácter raro por la codificación de Windows; no afecta a los datos.

## Contexto para la memoria (investigado el 10/12/2026)

### ¿Es viable un ordenador de ~500.000 qubits físicos?
- Hoy no existe. Las máquinas actuales tienen cientos o pocos miles de qubits físicos y unas decenas de qubits lógicos:
    - QuEra (en AIST, Japón): ~260 qubits físicos y ~37 lógicos (IEEE Spectrum).
    - Microsoft + Atom Computing, "Magne": 50 qubits lógicos con ~1.200 físicos, operativo a principios de 2027 (IEEE Spectrum).
    - IBM Nighthawk r3: 2.034 dispositivos físicos en el chip (eWeek, nov 2026).
    - IBM Starling (objetivo 2029): 200 qubits lógicos y circuitos de 100 millones de puertas (blog de IBM).
- Para ECDLP-256 harían falta ~1.200 qubits lógicos y ~90 millones de Toffoli (Google 2026): el número de puertas ya se parece a Starling, pero hacen falta unas 6 veces más qubits lógicos.
- Ojo: un qubit lógico puede necesitar de 1.000 a 10.000 físicos según la tasa de error (GCN). Mi supuesto de 400 físicos por lógico sale de Google y es optimista (error 10^-3 y conectividad plana).
- Google fijó 2029 como fecha para su propia migración a criptografía postcuántica (blog de Google, 25/03/2026).

### Noticias de Anthropic sobre criptografía
- 28/07/2026: Claude Mythos Preview encontró un ataque mejorado contra HAWK (candidato de firma postcuántica de NIST) y rompió una versión reducida de AES-128 (7 de 10 rondas). No afecta a los estándares en uso.
- 30/11/2026: Anthropic publicó cuatro artículos sobre criptografía de retículos. Un modelo Claude no publicado encontró un algoritmo cuántico teórico contra los problemas matemáticos de ML-KEM (Kyber) y ML-DSA, pero solo es mejor con claves mucho más grandes que las reales. Escala "galáctica", sin efecto práctico.
- El grupo de expertos CIRG (21 criptógrafos) y Anthropic recomiendan seguir migrando a criptografía postcuántica: RSA y las curvas elípticas (las de Bitcoin) necesitan muchos menos recursos cuánticos para romperse que este nuevo ataque.
- Relación con el proyecto: la amenaza inmediata sigue siendo Shor contra las curvas elípticas (lo que hace este proyecto), y la solución propuesta (migrar a ML-KEM/Kyber, práctica S11) sigue siendo la recomendada.
- Actualización del paso 4: qubits físicos con dos tipos de hardware (estimacion.py):
    - Hardware muy bueno (≈400 físicos por lógico, supuesto de Google): Google 2026 ~480.000; Roetteler 2017 ~932.000.
    - Hardware genérico (≈1.000 físicos por lógico, parte baja del rango típico 1.000-10.000): Google 2026 ~1,2 millones; Roetteler 2017 ~2,3 millones.
    - Con el peor caso del rango (10.000 por lógico) serían ~12 millones (Google) y ~23 millones (Roetteler).

## Paso 5: gráfica comparativa (grafica.py → grafica_comparativa.png)

- Eje x: tamaño de la clave (8 a 256 bits). Eje y: tiempo en segundos, escala logarítmica.
- Puntos: tiempos medidos (paso 2). Líneas discontinuas: extrapolación clásica. Líneas continuas: estimación cuántica con Roetteler (2017). Estrellas: Google (2026) a 256 bits.
- Líneas de referencia: 10 minutos (bloque de Bitcoin), 1 año y edad del universo.
- Lectura: los ataques clásicos crecen en línea recta (exponencial) y a 256 bits superan con mucho la edad del universo; los cuánticos crecen muy despacio (polinómico). El cuántico rápido de Google 2026 queda por debajo de los 10 minutos (responde al OE5).
