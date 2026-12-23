# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    n = int(e[0])
    P = [i for i in range(2, n + 1) if all(i % d for d in range(2, int(i ** 0.5) + 1))]
    return [str(P), str(len(P))]
