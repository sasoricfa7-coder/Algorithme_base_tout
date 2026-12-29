# EVANA - Bibliothèque native — listes
# Copyright (C) 2026 SASORI

from .natif_base import Native, leve_erreur


# ═══════════════════════════════════════════════════════════════════════════
#   HELPERS — LISTES
# ═══════════════════════════════════════════════════════════════════════════

def _inserer(L: list, i: int, x) -> None:
    if i < -len(L) or i > len(L):
        leve_erreur(
            f"inserer : position {i} invalide, la liste a {len(L)} élément(s) "
            f"(valeurs permises : {-len(L)} à {len(L)}) // inserer: invalid position"
        )
    L.insert(i, x)


def _supprimer(L: list, i: int) -> None:
    if not L:
        leve_erreur("supprimer : la liste est vide // supprimer: the list is empty")
    if i < -len(L) or i >= len(L):
        leve_erreur(
            f"supprimer : position {i} invalide, la liste a {len(L)} élément(s) "
            f"(valeurs permises : {-len(L)} à {len(L)-1}) // supprimer: invalid position"
        )
    del L[i]


def _position(L: list, x) -> int:
    if x not in L:
        leve_erreur(
            f"position : l'élément {x!r} est absent de la liste (utilisez contient avant) // "
            f"position: element is not in the list (use contient first)"
        )
    return L.index(x)


def _somme(L: list) -> int | float:
    total = 0
    for elem in L:
        if not isinstance(elem, (int, float)) or isinstance(elem, bool):
            leve_erreur(
                f"somme : la liste doit contenir des nombres "
                f"(élément reçu : {type(elem).__name__}) // somme: list must contain numbers"
            )
        total = total + elem
    return total


def _moyenne(L: list) -> float:
    if not L:
        leve_erreur("moyenne : la liste est vide (division par zéro) // moyenne: empty list (division by zero)")
    return _somme(L) / len(L)


def _inverser_liste(L: list) -> list:
    return list(reversed(L))


def _sous_liste(L: list, debut: int, nb: int) -> list:
    if debut < 0:
        leve_erreur("sous_liste : le début doit être >= 0 // sous_liste: start must be >= 0")
    if debut > len(L):
        leve_erreur(f"sous_liste : début {debut} dépasse la taille {len(L)} // sous_liste: start beyond size")
    if nb <= 0:
        leve_erreur("sous_liste : le nombre d'éléments doit être > 0 // sous_liste: count must be > 0")
    if debut + nb > len(L):
        leve_erreur(
            f"sous_liste : extraction [{debut}..{debut+nb}] dépasse la taille {len(L)} // "
            f"sous_liste: extraction beyond size"
        )
    return L[debut:debut + nb]


def _joindre_listes(L1: list, L2: list) -> list:
    return L1 + L2


# ═══════════════════════════════════════════════════════════════════════════
#   DICTIONNAIRE
# ═══════════════════════════════════════════════════════════════════════════

BIBLIOTHEQUE_LISTES: dict[str, Native] = {
    # ── INSTRUCTIONS (retour "rien") ── MUTENT l'argument 0 (mute=(0,))
    "ajouter":        Native(("liste", "element"),            "rien", list.append, mute=(0,)),
    "inserer":        Native(("liste", "entier", "element"),  "rien", _inserer,   mute=(0,)),
    "supprimer":      Native(("liste", "entier"),             "rien", _supprimer, mute=(0,)),
    "vider":          Native(("liste",),                      "rien", list.clear, mute=(0,)),
    "trier":          Native(("liste",),                      "rien", list.sort,  mute=(0,)),

    # ── EXPRESSIONS ── ne mutent PAS (mute=() par défaut)
    "longueur":       Native(("liste",), "entier", len),
    "contient":       Native(("liste", "element"), "booleen", lambda L, x: x in L),
    "position":       Native(("liste", "element"), "entier", _position),
    "somme":          Native(("liste numerique",), "numerique", _somme),
    "moyenne":        Native(("liste numerique",), "reel", _moyenne),
    "inverser_liste": Native(("liste",), "liste", _inverser_liste),
    "sous_liste":     Native(("liste", "entier", "entier"), "liste", _sous_liste),
    "joindre_listes": Native(("liste", "liste"), "liste", _joindre_listes),
}
