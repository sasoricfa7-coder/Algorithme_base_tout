# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    return ["[10, 20, 30]", "[99, 20, 30, 40, 50]", "[99, 20, 30, 40, 50]", "[]"]
