from TYPES_CREER.__parseur import *
from INTERPRETEUR.interpreteur_base import SignalRetour

class Interpreteur_Controle:

    def executer_si(self, inst):
        condition = self.evaluer_expression(inst.condition)
        if condition:
            for sub_inst in inst.alors:
                self.executer_instruction(sub_inst)
        elif inst.sinon:
            for sub_inst in inst.sinon:
                self.executer_instruction(sub_inst)

    def executer_cas(self, inst):
        valeur_cible = self.evaluer_expression(inst.expression)
        type_cible = None
        if isinstance(inst.expression, Identifiant):
            type_cible = self.tout_type.get(inst.expression.nom)
        trouve = False
        for branche in inst.branches:
            valeur_branche = self.evaluer_expression(branche.valeur)
            if type_cible == "caractere" and not isinstance(branche.valeur, Caractere):
                self.gestion_erreur("Incompatibilité de type à l'exécution : la branche doit être un caractère entre simples quotes ' '.", inst.ligne)
            if valeur_cible == valeur_branche:
                trouve = True
                for sub_inst in branche.instructions:
                    self.executer_instruction(sub_inst)
                break
        if not trouve and inst.sinon:
            for sub_inst in inst.sinon:
                self.executer_instruction(sub_inst)

    def executer_pour(self, inst):
        nom_indice = inst.indice.nom
        val_debut = self.evaluer_expression(inst.debut)
        val_fin = self.evaluer_expression(inst.fin)
        val_pas = self.evaluer_expression(inst.pas)
        if val_pas == 0:
            self.gestion_erreur("Le pas d'une boucle 'pour' ne peut pas être nul", inst.ligne)
        self.env_courant.definir(nom_indice, val_debut)
        while True:
            courant = self.env_courant.obtenir(nom_indice, inst.ligne)
            if (val_pas > 0 and courant > val_fin) or (val_pas < 0 and courant < val_fin):
                break
            for sub_inst in inst.corps:
                self.executer_instruction(sub_inst)
            courant = self.env_courant.obtenir(nom_indice, inst.ligne)
            self.env_courant.modifier(nom_indice, courant + val_pas, inst.ligne)

    def executer_tant_que(self, inst):
        while self.evaluer_expression(inst.condition):
            for sub_inst in inst.corps:
                self.executer_instruction(sub_inst)

    def executer_repeter(self, inst):
        while True:
            for sub_inst in inst.corps:
                self.executer_instruction(sub_inst)
            if self.evaluer_expression(inst.condition):
                break

    def executer_retourne(self, inst):
        valeur = self.evaluer_expression(inst.valeur)
        raise SignalRetour(valeur)
