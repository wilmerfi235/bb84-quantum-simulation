import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

def simular_canal_ideal(num_bits=1000):
    np.random.seed(42)
    
    # Paso 1: Alice y Bob lanzan monedas
    alice_bits = np.random.randint(0, 2, num_bits) #Lo que Alice quiere enviar
    alice_bases = np.random.randint(0, 2, num_bits) #Qué papel usa Alice para escribir
    bob_bases = np.random.randint(0, 2, num_bits) #Qué papel usa Bob para leer

    # Un cúbit por cada bit transmitido, todo en un solo circuito
    #Se construye el "experimento"
    #Se crean 1000 fotones (cúbits), uno por cada bit, y 1000 casillas para anotar lo que Bob mide
    #
    #Después, para cada fotón, el código hace estas 4 cosas en orden:
    #Alice escribe el bit. Si el bit es 1, aplica x (voltea el fotón de 0 a 1). Si es 0, no hace nada.
    #Alice elige el papel. Si eligió el papel X, aplica h, que "inclina" el fotón en diagonal.
    #El fotón viaja. El código no hace nada aquí, porque no hay espía ni ruido. El fotón llega intacto. (Este es el hueco donde en otro escenario actuaría Eve.)
    #Bob lee. Si eligió el papel X, aplica h para "enderezar" el fotón y luego mide con measure, que le da un 0 o un 1.
    qc = QuantumCircuit(num_bits, num_bits)
    for i in range(num_bits):
        if alice_bits[i] == 1:
            qc.x(i)
        if alice_bases[i] == 1:
            qc.h(i)
        # [CANAL IDEAL: sin Eve]
        if bob_bases[i] == 1:
            qc.h(i)
        qc.measure(i, i)

    #Se ejecuta
    #Se le pide al simulador que haga el experimento una sola vez con los 1000 fotones a la vez. 
    #El stabilizer es un modo rápido de simular, adecuado porque solo se usan operaciones sencillas.
    sim = AerSimulator(method="stabilizer")  # rápido: solo hay puertas Clifford
    res = sim.run(qc, shots=1, memory=True).result()
    
    #Se recogen las lecturas de Bob
    #El simulador devuelve un texto largo como "0110100..." con lo que Bob midió. 
    #Hay un detalle curioso: Qiskit lo escribe al revés (el primer fotón queda al final). 
    #Por eso se usa reversed: pone la lista en el orden correcto para que la lectura nº 1 corresponda al fotón nº 1.
    mem = res.get_memory()[0]          # cadena de num_bits caracteres
    bob_results = np.array([int(b) for b in reversed(mem)])  # Qiskit invierte el orden

    #Alice y Bob comparan sus papeles (clave tamizada)
    #Ahora Alice y Bob se dicen solo qué papel usó cada uno (no los bits)
    #Mismo papel → la lectura de Bob es fiable. Se queda.
    #Distinto papel → la lectura fue al azar. Se tira.
    #Como cada uno elige al azar, coinciden más o menos la mitad de las veces. Por eso salen 501 de 1000.
    coinciden = (alice_bases == bob_bases)
    alice_sifted = alice_bits[coinciden]
    bob_sifted = bob_results[coinciden]

    #Se comprueba si hubo errores (QBER)
    #Alice y Bob comparan su clave: ¿alguna posición es distinta?
    #Se cuentan las diferencias.
    #Se dividen entre el total de la clave.
    #Ese porcentaje es el QBER (tasa de error). Si fuera distinto de 0, sospecharían que alguien interfirió o que hay ruido.
    errores = np.sum(alice_sifted != bob_sifted)
    qber = errores / len(alice_sifted) if len(alice_sifted) > 0 else 0.0
    return qber, len(alice_sifted)

qber, n = simular_canal_ideal(1000)
print("=== ESCENARIO 1: CANAL IDEAL ===")
print(f"  - Longitud Clave Tamizada: {n} bits")
print(f"  - Tasa de Error QBER: {qber * 100:.2f}%")
#
#Resumen:
#El código simula a Alice enviando 1000 fotones a Bob, cada uno escrito y leído con un "papel" 
#elegido al azar; luego se quedan solo con los casos en que ambos eligieron el mismo papel, y 
#comprueban que en todos ellos Bob leyó el mismo bit que Alice envió.