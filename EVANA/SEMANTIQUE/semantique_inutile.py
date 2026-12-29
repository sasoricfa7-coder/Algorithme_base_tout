from TYPES_CREER.__parseur import *
from TYPES_CREER import __config as config_globale

# (nom de l'interrupteur, nom de la méthode) : on ajoute une ligne par famille
FAMILLES_INUTILE = [
    ("expressions", "inutile_expressions"),
    ("conditions", "inutile_conditions"),
    ("branches", "inutile_branches"),
    ("cas", "inutile_cas"),
    ("valeurs", "inutile_valeurs"),
]

MESSAGES_INUTILE = {}  # rempli famille par famille (voir la fiche)


class semantique_inutile:

    def verifier_inutile(self) -> None:
        self.inutile_bloc(self.ast.corps)
        for fonction in self.ast.fonctions:
            self.inutile_bloc(fonction.corps)
        for procedure in self.ast.procedures:
            self.inutile_bloc(procedure.corps)

    def inutile_bloc(self, instructions: list) -> None:
        for instruction in instructions:
            for interrupteur, methode in FAMILLES_INUTILE:
                if config_globale.INUTILE_ACTIFS.get(interrupteur) and hasattr(self, methode):
                    getattr(self, methode)(instruction)
            if isinstance(instruction, Si):
                self.inutile_bloc(instruction.alors)
                self.inutile_bloc(instruction.sinon)
            elif isinstance(instruction, Cas):
                for branche in instruction.branches:
                    self.inutile_bloc(branche.instructions)
                self.inutile_bloc(instruction.sinon)
            elif isinstance(instruction, (Pour, TantQue, Repeter)):
                self.inutile_bloc(instruction.corps)
