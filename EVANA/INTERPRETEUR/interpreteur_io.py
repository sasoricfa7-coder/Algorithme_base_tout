import math
from TYPES_CREER.__parseur import *

class Interpreteur_IO:
    def executer_ecrire(self, inst):
        for arg in inst.arguments:
            valeur = self.evaluer_expression(arg)
            if isinstance(valeur, bool):
                valeur = "FAUX" if valeur is False else "VRAI"
            elif isinstance(valeur, (int, float)):
                valeur = self.formater(valeur)
            print(valeur, end=" ")
        print()

    def executer_lire(self, inst):
        for cible in inst.cibles:
            nom = cible.nom
            saisie = input()
            match self.tout_type[nom]:
                case "entier":
                    if not saisie.isascii():
                        self.gestion_erreur(f"{nom} : un nombre ne doit contenir que des chiffres ASCII (reçu : '{saisie}')", inst.ligne)
                    try:
                        saisie = int(saisie)
                    except ValueError:
                        self.gestion_erreur(f"{nom} est un entier et ne peut pas recevoir '{saisie}'", inst.ligne)
                case "reel":
                    if not saisie.isascii():
                        self.gestion_erreur(f"{nom} : un nombre ne doit contenir que des chiffres ASCII (reçu : '{saisie}')", inst.ligne)
                    try:
                        saisie = float(saisie)
                    except ValueError:
                        self.gestion_erreur(f"{nom} est un réel et ne peut pas recevoir '{saisie}'", inst.ligne)
                    if not math.isfinite(saisie):
                        self.gestion_erreur(f"{nom} est un réel et ne peut pas recevoir 'nan' ou 'inf'", inst.ligne)
                case "booleen":
                    self.gestion_erreur("On ne peut pas affecter un contenu à un booléen", inst.ligne)
                case "caractere":
                    if len(saisie) != 1:
                        self.gestion_erreur(f"{nom} est un caractère et doit recevoir qu'un seul élément", inst.ligne)
            if isinstance(cible, Identifiant):
                self.env_courant.modifier(nom, saisie, inst.ligne)
            else:
                tableau = self.env_courant.obtenir(nom, inst.ligne)
                indices = [self.evaluer_expression(idx) for idx in cible.indices]
                self.ecrire_tableau(tableau, indices, saisie, inst.ligne)
