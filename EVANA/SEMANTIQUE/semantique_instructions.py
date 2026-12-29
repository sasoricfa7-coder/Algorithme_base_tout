# EVANA - pseudo-code algorithmique en français
# Copyright (C) 2026 SASORI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

from TYPES_CREER.__parseur import *
from SEMANTIQUE.tables import TableSymboles
from SEMANTIQUE.symbole import Symbole

class semantique_instructions:

    def refuser_nom_moteur(self, nom: str, ligne: int) -> None:
        if nom in self.moteurs_noms and not self.tables.est_declare(nom):
            self.tables.erreur(
                f"'{nom}' vient d'un moteur et ne peut pas être modifié 🚫 // '{nom}' comes from an engine and cannot be modified",
                ligne,
            )

    def visiter_affectation(self, instruction: Affectation) -> None:
        self.refuser_nom_moteur(instruction.cible.nom, instruction.ligne)
        symbole: Symbole = self.tables.rechercher(instruction.cible.nom, instruction.ligne)
        symbole.est_utilise = True   # ✅ la cible d'une affectation est "utilisée"

        if symbole.est_verrouille:
            self.tables.erreur(f"Impossible de modifier '{symbole.nom}' car c'est l'indice d'une boucle 'pour' en cours d'exécution.", instruction.ligne)

        if symbole.nature == "procedure":
            self.tables.erreur(f"On ne peut pas affecter une procédure vu qu'elle ne retourne rien : {symbole.nom}", instruction.ligne)

        if symbole.nature == "tableau" and not isinstance(instruction.cible, Indexation):
            # ✅ Exception : T ← f(...) où f retourne un tableau
            if not isinstance(instruction.valeur, AppelFonction):
                self.tables.erreur(f"L'affectation globale du tableau '{symbole.nom}' est interdite. Vous devez copier les éléments un par un.", instruction.ligne)

        if symbole.est_constante:
            self.tables.erreur("Une constante est immuable donc par conséquent affectation impossible.", instruction.ligne)

        # Interdiction de l'affectation d'une variable à elle-même (ex: x <- x)
        if isinstance(instruction.cible, Identifiant) and isinstance(instruction.valeur, Identifiant):
            if instruction.cible.nom == instruction.valeur.nom:
                self.tables.erreur(f"Réaffectation d'une variable à elle-même interdite : '{instruction.cible.nom} <- {instruction.valeur.nom}' n'a pas de sens 🚫", instruction.ligne)

        # Interdiction de la réaffectation d'un élément de tableau à lui-même (ex: T(i) <- T(i))
        if isinstance(instruction.cible, Indexation) and isinstance(instruction.valeur, Indexation):
            if instruction.cible.nom == instruction.valeur.nom and instruction.cible.indices == instruction.valeur.indices:
                self.tables.erreur(f"Réaffectation de l'élément de tableau à lui-même interdite : '{instruction.cible.nom}' 🚫", instruction.ligne)

        if isinstance(instruction.cible, Indexation):

            if symbole.nature not in ("tableau", "liste"):
                self.tables.erreur(f"La variable '{instruction.cible.nom}' est de type '{symbole.type}', ce n'est pas un tableau/liste. Impossible d'utiliser des parenthèses. 🚫", instruction.ligne)

            if symbole.nature == "liste" and not instruction.cible.crochets:
                self.tables.erreur(
                    f"'{instruction.cible.nom}' est une liste : utilisez des crochets, par exemple {instruction.cible.nom}[0] // '{instruction.cible.nom}' is a list: use square brackets, for example {instruction.cible.nom}[0] 🚫",
                    instruction.ligne,
                )

            if symbole.nature == "tableau" and instruction.cible.crochets:
                self.tables.erreur(
                    f"'{instruction.cible.nom}' est un tableau : utilisez des parenthèses, par exemple {instruction.cible.nom}(0) // '{instruction.cible.nom}' is an array: use parentheses, for example {instruction.cible.nom}(0) 🚫",
                    instruction.ligne,
                )

            self.visiter_indexation_statique(symbole, instruction.cible)
            if len(instruction.cible.indices) != symbole.nb_dimensions:
                if symbole.nature == "liste":
                    self.tables.erreur(
                        "Une liste n'a qu'un seul indice // A list has only one index 🚫",
                        instruction.ligne,
                    )
                self.tables.erreur(f"Le tableau '{symbole.nom}' attend {symbole.nb_dimensions} dimension(s), mais {len(instruction.cible.indices)} ont été fournies.", instruction.ligne)
            for indice in instruction.cible.indices:
                type_indice = self.obtenir_type_expression(indice)
                if type_indice != "entier":
                    self.tables.erreur(
                        f"L'indice de '{instruction.cible.nom}' doit être un entier, pas '{type_indice}' // The index of '{instruction.cible.nom}' must be an integer, not '{type_indice}' 🚫",
                        instruction.ligne,
                    )

        type_affecte = self.obtenir_type_expression(instruction.valeur)

        # Le type "cible" dépend de ce qu'on affecte
        if isinstance(instruction.cible, Indexation):
            type_cible = symbole.type
        else:
            if symbole.nature == "tableau":
                type_cible = f"tableau {symbole.type}"
            elif symbole.nature == "liste":
                type_cible = f"liste {symbole.type}"
            else:
                type_cible = symbole.type
        
        # ✅ Compatibilité Hassan El Bahi : "a" (chaine de 1) affecté à un caractere

        if isinstance(instruction.cible, Indexation):
            genre_fr = "Le tableau" if symbole.nature == "tableau" else "La liste"
            genre_en = "The array" if symbole.nature == "tableau" else "The list"
            msg_type = (f"{genre_fr} '{symbole.nom}' est de type '{type_cible}' : ses éléments doivent être de type '{type_cible}', pas '{type_affecte}' // "
                        f"{genre_en} '{symbole.nom}' is of type '{type_cible}': its elements must be of type '{type_cible}', not '{type_affecte}' 🚫")
        else:
            msg_type = (f"Type incompatible : impossible d'affecter un '{type_affecte}' à une variable de type '{type_cible}' // "
                        f"Incompatible type: cannot assign a '{type_affecte}' to a variable of type '{type_cible}' 🚫")

        if type_cible == "caractere" and type_affecte == "chaine":
            if isinstance(instruction.valeur, ChaineCaractere) and len(instruction.valeur.valeur) == 1:
                pass  # accepté
            else:
                self.tables.erreur(
                    msg_type,
                    instruction.ligne
                )

        elif type_affecte == "inconnu":
            # ✅ V4.1 : le type sera vérifié à l'exécution via exiger_type
            pass

        elif type_affecte == "liste vide" and type_cible.startswith("liste "):
            pass  # [] accepté : le type vient de la cible

        elif type_cible != type_affecte:
            if "liste" in type_cible and "liste" in type_affecte:
                self.tables.erreur(
                    f"Listes incompatibles : '{type_cible}' et '{type_affecte}' // Incompatible lists: '{type_cible}' and '{type_affecte}' 🚫",
                    instruction.ligne,
                )
            if not (type_cible == "reel" and type_affecte == "entier"):
                self.tables.erreur(
                    msg_type,
                    instruction.ligne
                )
        symbole.est_initialise = True

    def visiter_ecrire(self, instruction: Ecrire) -> None:
        for element in instruction.arguments :
            type_element = self.obtenir_type_expression(element)
            if type_element.startswith("tableau"):
                self.tables.erreur("Impossible d'afficher un tableau entier : affichez ses éléments un par un // Cannot print a whole array: print its elements one by one 🚫", instruction.ligne)

        if instruction.fin is not None:
            type_fin = self.obtenir_type_expression(instruction.fin)
            if type_fin not in ("chaine", "caractere"):
                self.tables.erreur(
                    f"fin(...) doit être une chaîne ou un caractère, pas '{type_fin}' 🚫",
                    instruction.ligne,
                )

    def visiter_lire(self, instruction: Lire) -> None:
        for element in instruction.cibles :
            self.refuser_nom_moteur(element.nom, instruction.ligne)
            symbole: Symbole = self.tables.rechercher(element.nom, instruction.ligne)
            if symbole.est_constante:
                self.tables.erreur("Impossible de lire dans une constante.", instruction.ligne)
            elif symbole.type == "booleen":
                self.tables.erreur("On ne peut pas lire un booléen. Veuillez faire une affectation directe.", instruction.ligne)
            elif symbole.est_verrouille:
                self.tables.erreur(f"Impossible de modifier '{symbole.nom}' via 'lire' car c'est l'indice d'une boucle 'pour' en cours d'exécution. 🚫", instruction.ligne)
            elif isinstance(element, Indexation):
                if symbole.nature == "liste" and not element.crochets:
                    self.tables.erreur(
                        f"'{element.nom}' est une liste : utilisez des crochets, par exemple {element.nom}[0] // '{element.nom}' is a list: use square brackets, for example {element.nom}[0] 🚫",
                        instruction.ligne,
                    )
                if symbole.nature == "tableau" and element.crochets:
                    self.tables.erreur(
                        f"'{element.nom}' est un tableau : utilisez des parenthèses, par exemple {element.nom}(0) // '{element.nom}' is an array: use parentheses, for example {element.nom}(0) 🚫",
                        instruction.ligne,
                    )
                if symbole.nature == "liste" and len(element.indices) != 1:
                    self.tables.erreur(
                        f"Une liste n'a qu'un seul indice : {element.nom}[i] // A list has only one index: {element.nom}[i] 🚫",
                        instruction.ligne,
                    )
                for args in element.indices:
                    self.obtenir_type_expression(args)
            elif symbole.nature == "liste":
                self.tables.erreur(
                    "Impossible de lire une liste entière : lisez ses éléments un par un // Cannot read a whole list: read its elements one by one 🚫",
                    instruction.ligne,
                )

            symbole.est_initialise = True
            symbole.est_lu = True

    def visiter_indexation_statique(self, symbole: Symbole, indexation: Indexation):
        # Si les indices sont des nombres littéraux et que les dimensions sont connues
        for i, indice_expr in enumerate(indexation.indices):
            if isinstance(indice_expr, Nombre) and i < len(symbole.dimensions_statiques):
                taille_max = symbole.dimensions_statiques[i]
                if indice_expr.valeur < 0 or indice_expr.valeur > taille_max:
                    self.tables.erreur(
                        f"Débordement de tableau détecté à la compilation : "
                        f"indice {indice_expr.valeur} hors des bornes [1..{taille_max - 1}] pour '{symbole.nom}' 🚫",
                        symbole.ligne
                    )

    def visiter_appel_instruction(self, instruction: AppelInstruction) -> None:
        if (instruction.nom in BIBLIOTHEQUE_LISTES or instruction.nom in BIBLIOTHEQUE) and not self.tables.est_declare(instruction.nom):

            liste = None
            if instruction.nom in BIBLIOTHEQUE_LISTES and instruction.arguments and isinstance(instruction.arguments[0], Identifiant):
                liste = self.tables.rechercher(instruction.arguments[0].nom, instruction.ligne)
                deja_utilise = liste.est_utilise

            retour = self.verifier_appel_bibliotheque(instruction)
            if liste is not None:
                liste.est_utilise = deja_utilise

            if retour != "rien":
                self.tables.erreur(
                    message=f"{instruction.nom} renvoie une valeur : utilisez-la (par exemple Ecrire({instruction.nom}(...))) // {instruction.nom} returns a value: use it (for example Ecrire({instruction.nom}(...))) 🚫",
                    ligne=instruction.ligne,
                )

            # ✅ Vérifie chaque argument déclaré muté par la native
            native = BIBLIOTHEQUE_LISTES.get(instruction.nom) or BIBLIOTHEQUE.get(instruction.nom)
            if native and native.mute:
                for idx in native.mute:
                    if idx >= len(instruction.arguments):
                        continue
                    arg = instruction.arguments[idx]
                    if isinstance(arg, Identifiant):
                        sym = self.tables.rechercher(arg.nom, instruction.ligne)
                        if sym.est_constante:
                            self.tables.erreur(
                                f"Impossible de modifier '{sym.nom}' : c'est une constante // "
                                f"Impossible to modify '{sym.nom}': it is a constant 🚫",
                                instruction.ligne,
                            )
            return
        # V1 : appel de moteur externe en instruction
        if instruction.nom in self.moteurs_noms:
            self.moteurs_utilises.add(instruction.nom)
            for arg in instruction.arguments:
                self.obtenir_type_expression(arg, est_condition=False)
            return

        symbole: Symbole = self.tables.rechercher(instruction.nom, instruction.ligne)
        if symbole.nature != "procedure":
            self.tables.erreur(f"L'identifiant '{instruction.nom}' n'est pas une procédure appelable.", instruction.ligne)

        arguments: list = []
        for element in instruction.arguments:
            arguments.append(self.obtenir_type_expression(element))

        if len(arguments) == len(symbole.parametres):
            for position, (recu, attendu) in enumerate(zip(arguments, symbole.parametres), start=1):
                if recu != attendu:
                    # ✅ Promotion entier → reel (comme en C)
                    if not (recu == "entier" and attendu == "reel") and not (recu == "liste vide" and attendu.startswith("liste ")):
                        self.tables.erreur(
                            f"Argument {position} de '{instruction.nom}' : type '{attendu}' attendu, '{recu}' reçu // Argument {position} of '{instruction.nom}': expected '{attendu}', got '{recu}' 🚫",
                            instruction.ligne
                        )
        else:
            self.tables.erreur("Le nombre de paramètre des procedures doivent être egale au nombre passer en paramètre", instruction.ligne)
        symbole.est_utilise = True


    def appel_instruction(self, grande_instruction: list[Instruction]) -> None:
        if grande_instruction:
            retour_rencontrer: bool = False
            for instruction in grande_instruction:
                if retour_rencontrer:
                    self.tables.erreur("Code inaccessible détecté après une instruction 'retourne' 🚫", instruction.ligne)
                    
                self.visiter_instruction(instruction)
                if isinstance(instruction, Retourne):
                    retour_rencontrer = True
