# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    return ["premier=5 dernier=8 milieu=26 tout=[5, 13, 8]", "lettre=b"]
