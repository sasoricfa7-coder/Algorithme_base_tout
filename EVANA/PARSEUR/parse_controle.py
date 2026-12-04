from TYPES_CREER.__parseur import *

class Parse_Controle:

    def parse_si(self) -> Si:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "si")
        condition: Expression = self.parse_expression()
        self.consommer("mots_cles", "alors")
        alors: list[Instruction] = self.parse_instructions()
        sinon: list[Instruction] = []
        if self.token_courant()["valeur"] == "sinon" :
            self.consommer("mots_cles", "sinon")
            sinon = self.parse_instructions()
        self.consommer("mots_cles", "fin si")
        return Si(condition, alors, sinon, token_debut["ligne"])

    def parse_cas(self) -> Cas:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "cas")
        nom: Identifiant | Indexation = self.parse_cible()
        self.consommer("mots_cles", "vaut")
        les_branches: list[BrancheCas] = []
        while self.token_courant()["valeur"] not in ("fin cas", "sinon") :
            les_branches.append(self.parse_branche_cas())
            
        if self.token_courant()["valeur"] != "sinon" :
            self.erreur("Le Sinon est obligatoire dans Cas", token_debut["ligne"])
            
        self.consommer("mots_cles", "sinon")
        self.consommer("declaration_type")
        sinon: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "fin cas")
        return Cas(nom, les_branches, sinon, token_debut["ligne"])

    def parse_branche_cas(self) -> BrancheCas:
        token_debut = self.token_courant()
        valeur: Expression = self.parse_expression()
        self.consommer("declaration_type")
        if self.token_courant()["valeur"] in ("si", "cas", "pour", "tant que", "repeter") :
            self.erreur("Un bloc ne peut pas tenir sur une ligne dans un Cas : entourer le dans un debut ... fin", token_debut["ligne"])

        corps: list[Instruction] = []
        if self.token_courant()["valeur"] == "debut" :
            corps = self.parse_corps()
            if len(corps) < 2:
                self.erreur(
                    "Utilisation inutile de 'debut ... fin' : "
                    "un bloc 'debut ... fin' dans un cas doit contenir au moins 2 instructions. "
                    "Pour une seule instruction, écrivez-la directement sur la ligne.",
                    token_debut["ligne"],
                )
        else :
            corps = [self.parse_instruction()]
            self.fin_de_ligne()
        return BrancheCas(valeur, corps, token_debut["ligne"])

    def parse_pour(self) -> Pour:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "pour")
        indice: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        debut: Expression = self.parse_expression()
        self.consommer("identifiant", "a")
        fin: Expression = self.parse_expression()
        self.consommer("mots_cles", "pas")
        pas: Expression = self.parse_expression()
        self.consommer("mots_cles", "faire")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "fin pour")
        return Pour(Identifiant(indice, token_debut["ligne"]), debut, fin, pas, corps, token_debut["ligne"])

    def parse_tant_que(self) -> TantQue:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "tant que")
        condition: Expression = self.parse_expression()
        self.consommer("mots_cles","faire")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "fin tant que")
        return TantQue(condition, corps, token_debut["ligne"])

    def parse_repeter(self) -> Repeter:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "repeter")
        corps: list[Instruction] = self.parse_instructions()
        self.consommer("mots_cles", "jusqu'a")
        condition: Expression = self.parse_expression()
        return Repeter(corps, condition, token_debut["ligne"])

