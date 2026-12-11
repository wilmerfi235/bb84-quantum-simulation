import numpy as np
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit_aer import AerSimulator


def simular_con_eve(num_bits=1000):
    np.random.seed(42)  # Reproducibilidad

    # 1. Datos aleatorios (0 = base Z, 1 = base X)
    #Es igual que en el escenario 1, con una lista nueva: eve_bases. 
    #Eve no sabe qué base usó Alice, así que elige la suya al azar para cada fotón.
    alice_bits = np.random.randint(0, 2, num_bits)
    alice_bases = np.random.randint(0, 2, num_bits)
    bob_bases = np.random.randint(0, 2, num_bits)
    eve_bases = np.random.randint(0, 2, num_bits)  # Eve también elige al azar

    # 2. Circuito: un cúbit por fotón y dos registros clásicos
    qr = QuantumRegister(num_bits, "q")

    #El circuito y los dos registros clásicos
    cr_eve = ClassicalRegister(num_bits, "eve")  # lo que mide Eve
    cr_bob = ClassicalRegister(num_bits, "bob")  # lo que mide Bob
    qc = QuantumCircuit(qr, cr_eve, cr_bob)

    for i in range(num_bits):
        # --- Preparación de Alice ---
        if alice_bits[i] == 1:
            qc.x(qr[i])         
        if alice_bases[i] == 1:
            qc.h(qr[i])

        # --- Interceptación de Eve ---
        if eve_bases[i] == 1:
            qc.h(qr[i])               # Eve mide en base X
        qc.measure(qr[i], cr_eve[i])  # Eve mide (el estado colapsa)
        if eve_bases[i] == 1:
            qc.h(qr[i])               # Eve reenvía en su misma base

        # --- Medición de Bob ---
        if bob_bases[i] == 1:
            qc.h(qr[i])
        qc.measure(qr[i], cr_bob[i])

    # 3. Simulación (puertas Clifford, método rápido)
    sim = AerSimulator(method="stabilizer", seed_simulator=123)
    res = sim.run(qc, shots=1, memory=True).result()

    # La memoria viene como "bits_bob bits_eve" (separados por espacio)
    bob_str, eve_str = res.get_memory()[0].split()
    bob_results = np.array([int(b) for b in reversed(bob_str)])
    eve_results = np.array([int(b) for b in reversed(eve_str)])

    # 4. Clave tamizada
    coinciden = alice_bases == bob_bases
    alice_sifted = alice_bits[coinciden]
    bob_sifted = bob_results[coinciden]
    eve_sifted = eve_results[coinciden]

    # 5. QBER
    errores = np.sum(alice_sifted != bob_sifted)
    qber = errores / len(alice_sifted) if len(alice_sifted) > 0 else 0.0

    # 6. Cuánta clave conoce Eve (en las posiciones tamizadas)
    eve_acierta = np.mean(alice_sifted == eve_sifted)

    return qber, len(alice_sifted), eve_acierta


qber, n, eve_info = simular_con_eve(num_bits=1000)
print("=== ESCENARIO 2: CON INTERCEPTACIÓN DE EVE ===")
print(f"  - Longitud Clave Tamizada: {n} bits")
print(f"  - Tasa de Error QBER: {qber * 100:.2f}%")
print(f"  - Información de Eve sobre la clave: {eve_info * 100:.1f}%")
if qber > 0.11:
    print("  - RESULTADO: ¡Espía detectado! (QBER > 11%). Se descarta la clave.")
else:
    print("  - RESULTADO: Canal seguro.")