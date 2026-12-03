from TYPES_CREER.__parseur import *

class Parse_Lire:

    def parse_lire(self) -> Lire:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "lire")
        self.consommer("PAREN_OUVRANT")
        cibles: list[Identifiant | Indexation] = []
        cibles.append(self.parse_cible())
        while self.token_courant()["type"] == "separateur" :
            self.consommer("separateur")
            cibles.append(self.parse_cible())
        self.consommer("PAREN_FERMANT")
        return Lire(cibles, token_debut["ligne"])


    def parse_cible(self) -> Identifiant | Indexation:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        if self.token_courant()["type"] == "PAREN_OUVRANT" :
            indices = self.parse_arguments()
            return Indexation(nom, indices, token_debut["ligne"])
        return Identifiant(nom, token_debut["ligne"])

