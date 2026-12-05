from TYPES_CREER.__parseur import *

class Interpreteur_Affectations:
    def executer_affectation(self, inst):
        valeur = self.evaluer_expression(inst.valeur)
        nom = inst.cible.nom
        if self.tout_type.get(nom) == "reel" and isinstance(valeur, int):
            valeur = float(valeur)
        if isinstance(inst.cible, Identifiant):
            self.env_courant.modifier(nom, valeur, inst.ligne)
        else:
            tableau = self.env_courant.obtenir(nom, inst.ligne)
            indices = [self.evaluer_expression(idx) for idx in inst.cible.indices]
            self.ecrire_tableau(tableau, indices, valeur, inst.ligne)
