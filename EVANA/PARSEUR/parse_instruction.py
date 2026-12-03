from TYPES_CREER.__parseur import *

class Parse_Instruction:


    def parse_instruction(self) -> Instruction :
        token_debut = self.token_courant()
        if token_debut["type"] == "identifiant" :
            if self.token_suivant()["type"] == "operateurs_affectation" :
                return self.parse_affectation()
            elif (self.token_suivant()["type"] == "PAREN_OUVRANT") :
                nom: str = token_debut["valeur"]
                self.consommer("identifiant")
                les_arguments = self.parse_arguments()
                if self.token_courant()["type"] == "operateurs_affectation" :
                    self.consommer("operateurs_affectation")
                    retour: Expression = self.parse_expression()
                    return Affectation(Indexation(nom, les_arguments, token_debut["ligne"]), retour, token_debut["ligne"])
                else :
                    return AppelInstruction(nom, les_arguments, token_debut["ligne"])
            else :
                self.erreur("Instruction invalide : identifiant tout seul", token_debut["ligne"])
        else :
            match token_debut["valeur"] :
                case "ecrire" : return self.parse_ecrire()
                case "lire" : return self.parse_lire()
                case "si" : return self.parse_si()
                case "cas": return self.parse_cas()
                case "pour": return self.parse_pour()
                case "tant que" : return self.parse_tant_que()
                case "repeter" : return self.parse_repeter()
                case "retourne" : return self.parse_retourne()
                case _ : self.erreur("voici ce qui était attendu : Identifiant | un mots clé", token_debut["ligne"])
