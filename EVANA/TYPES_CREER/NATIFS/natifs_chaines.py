# EVANA - Bibliothèque native — chaînes
# Copyright (C) 2026 SASORI

import math
from .natif_base import Native, leve_erreur


# ═══════════════════════════════════════════════════════════════════════════
#   HELPERS — CHAÎNES
# ═══════════════════════════════════════════════════════════════════════════

def _sous_chaine(s: str, debut: int, nb: int) -> str:
    if debut > len(s):
        leve_erreur(
            f"Le debut du decoupage depasse la chaine entière : longueur={len(s)} : vous voulez commencer a {debut}"
        )
    if debut + nb > len(s):
        leve_erreur(
            f"La longueur a extraire depasse la chaine entière: longueur={len(s)} : vous voulez commencer a {debut} et extraire {debut+nb} caractères"
        )
    if debut < 0:
        leve_erreur("Le debut de l'extraction doit être >= 0")
    if nb <= 0:
        leve_erreur("La longueur a extraire doit être > 0")
    return s[debut:debut + nb]


def _remplacer(s: str, ancien: str, nouveau: str) -> str:
    if ancien == nouveau:
        leve_erreur(
            "remplacer : le texte à remplacer et le nouveau texte sont identiques, l'opération est inutile // "
            "remplacer: the text to replace and the new text are identical, the operation is useless"
        )
    if ancien == ""or nouveau == "":
        leve_erreur(
            "remplacer : le texte à remplacer est vide, utilisez intercaler ou parsemer // "
            "remplacer: the text to replace is empty, use intercaler or parsemer"
        )
    return s.replace(ancien, nouveau)

def _intercaler(s: str, separateur: str) -> str:
    if separateur == "":
        leve_erreur(
            "intercaler : le séparateur est vide, l'opération est inutile // "
            "intercaler: the separator is empty, the operation is useless"
        )
    return separateur.join(s)


def _parsemer(s: str, separateur: str) -> str:
    if separateur == "":
        leve_erreur(
            "parsemer : le séparateur est vide, l'opération est inutile // "
            "parsemer: the separator is empty, the operation is useless"
        )
    return s.replace("", separateur)

def _compter(s: str, motif: str) -> int:
    if motif == "":
        leve_erreur("compter : le motif ne peut pas être vide // compter: pattern cannot be empty")
    return s.count(motif)


def _decouper(s: str, sep: str) -> list[str]:
    if sep == "":
        leve_erreur("decouper : le séparateur ne peut pas être vide // decouper: separator cannot be empty")
    return s.split(sep)


def _joindre(L: list, sep: str) -> str:
    for elem in L:
        if not isinstance(elem, str):
            leve_erreur(
                f"joindre : tous les éléments de la liste doivent être des chaînes "
                f"(élément reçu : {type(elem).__name__}) // joindre: all elements must be strings"
            )
    return sep.join(L)


def _gauche(s: str, n: int) -> str:
    if n < 0:
        leve_erreur("gauche : le nombre de caractères doit être >= 0 // gauche: count must be >= 0")
    return s[:n]


def _droite(s: str, n: int) -> str:
    if n < 0:
        leve_erreur("droite : le nombre de caractères doit être >= 0 // droite: count must be >= 0")
    if n == 0:
        return ""
    return s[-n:]


def _sans_espaces(s: str) -> str:
    return "".join(c for c in s if not c.isspace())


def _est_numerique(s: str) -> bool:
    s2 = s.strip()
    if s2 == "":
        return False
    try:
        int(s2)
        return True
    except ValueError:
        pass
    try:
        f = float(s2)
        return math.isfinite(f)
    except ValueError:
        return False


def _code_ascii(s: str) -> int:
    if len(s) != 1:
        leve_erreur(f"code_ascii : la chaîne doit contenir exactement 1 caractère (reçu : {len(s)})")
    return ord(s)


def _depuis_ascii(n: int) -> str:
    if n < 0 or n > 0x10FFFF:
        leve_erreur(f"caractere : code {n} hors de la plage Unicode (0 à {0x10FFFF})")
    try:
        return chr(n)
    except (ValueError, OverflowError):
        leve_erreur(f"caractere : code {n} invalide")


# ═══════════════════════════════════════════════════════════════════════════
#   DICTIONNAIRE
# ═══════════════════════════════════════════════════════════════════════════

BIBLIOTHEQUE_CHAINES: dict[str, Native] = {
    "longueur":       Native(("chaine",), "entier", len),
    "sous_chaine":    Native(("chaine", "entier", "entier"), "chaine", _sous_chaine),
    "majuscule":      Native(("chaine",), "chaine", str.upper),
    "minuscule":      Native(("chaine",), "chaine", str.lower),
    "nettoyer":       Native(("chaine",), "chaine", str.strip),
    "position":       Native(("chaine", "chaine"), "entier", str.find),
    "contient":       Native(("chaine", "chaine"), "booleen", lambda s, m: m in s),
    "remplacer":      Native(("chaine", "chaine", "chaine"), "chaine", _remplacer),
    "intercaler":     Native(("chaine", "chaine"), "chaine", _intercaler),
    "parsemer":       Native(("chaine", "chaine"), "chaine", _parsemer),
    "commence_par":   Native(("chaine", "chaine"), "booleen", str.startswith),
    "finit_par":      Native(("chaine", "chaine"), "booleen", str.endswith),
    "inverser":       Native(("chaine",), "chaine", lambda s: s[::-1]),
    "compter":        Native(("chaine", "chaine"), "entier", _compter),
    "est_numerique":  Native(("chaine",), "booleen", _est_numerique),
    "decouper":       Native(("chaine", "chaine"), "liste", _decouper),
    "joindre":        Native(("liste chaine", "chaine"), "chaine", _joindre),
    "code_ascii":     Native(("chaine",), "entier", _code_ascii),
    "depuis_ascii":   Native(("entier",), "chaine", _depuis_ascii),
    "gauche":         Native(("chaine", "entier"), "chaine", _gauche),
    "droite":         Native(("chaine", "entier"), "chaine", _droite),
    "sans_espaces":   Native(("chaine",), "chaine", _sans_espaces),
}
