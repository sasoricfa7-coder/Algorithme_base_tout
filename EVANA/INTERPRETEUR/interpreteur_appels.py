from UTILS.environnement import Environnement
from TYPES_CREER.__parseur import *

class Interpreteur_Appels:

    def executer_appel_instruction(self, inst):
        procedure: Procedure = self.procedures[inst.nom]
        arguments = [self.evaluer_expression(arg) for arg in inst.arguments]

        ancien_env = self.env_courant
        env_proc = Environnement(parent=None)
        self.env_courant = env_proc

        for parametre, arg in zip(procedure.parametres, arguments):
            if parametre.est_tableau and isinstance(arg, list):
                arg = self.copie_profonde(arg)

            if parametre.type == "reel" and isinstance(arg, int) and not isinstance(arg, bool):
                arg = float(arg)
            self.env_courant.definir(parametre.nom, arg)

        for decl in procedure.declarations:
            self.executer_instruction(decl)

        for sub_inst in procedure.corps:
            self.executer_instruction(sub_inst)

        self.env_courant = ancien_env
