# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    v=_ints(e); n=v[0]; L=[a*a for a in v[1:1+n] if a>0]
    return [str(L), str(sum(L)) if L else "vide"]
