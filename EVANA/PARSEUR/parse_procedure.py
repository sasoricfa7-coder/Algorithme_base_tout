from TYPES_CREER.__parseur import *

class Parse_Procedure:

    def parse_procedure(self) -> Procedure:
        token_debut = self.token_courant()
        self.consommer( "mots_cles","procedure")
        nom: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        parametre: list[Parametre] = self.parse_parametres()
        declaration: list[Declaration] = self.parse_declaration()
        corps_complet: list[Instruction] = self.parse_corps()

        return Procedure(nom, parametre, declaration, corps_complet, token_debut["ligne"])
