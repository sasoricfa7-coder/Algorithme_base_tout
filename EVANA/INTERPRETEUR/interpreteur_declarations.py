from TYPES_CREER.__parseur import *

class Interpreteur_Declarations:

    def executer_declaration_constante(self, inst):
        self.tout_type[inst.nom] = inst.type
        self.env_courant.definir(inst.nom, self.evaluer_expression(inst.valeur))

    def executer_declaration_variable(self, inst):
        self.tout_type[inst.nom] = inst.type
        self.env_courant.definir(inst.nom, self.aide_moi(inst.type))

    def executer_declaration_tableau(self, inst):
        self.tout_type[inst.nom] = inst.type
        if inst.type is None:
            tableau = [self.evaluer_expression(el) for el in inst.valeurs_initiales]
        else:
            valeur = self.aide_moi(inst.type)
            if len(inst.dimensions) == 1:
                dim1 = self.evaluer_expression(inst.dimensions[0])
                self.tableau_trop_grand(inst.nom, dim1, inst.ligne)
                tableau = [valeur for _ in range(dim1)]
            elif len(inst.dimensions) == 2:
                dim1 = self.evaluer_expression(inst.dimensions[0])
                dim2 = self.evaluer_expression(inst.dimensions[1])
                self.tableau_trop_grand(inst.nom, dim1, inst.ligne)
                self.tableau_trop_grand(inst.nom, dim2, inst.ligne)
                self.tableau_trop_grand(inst.nom, dim1 * dim2, inst.ligne)
                tableau = [[valeur for _ in range(dim2)] for _ in range(dim1)]
            else:
                self.gestion_erreur("Tableaux de plus de 2 dimensions non supportés", inst.ligne)
        self.env_courant.definir(inst.nom, tableau)
