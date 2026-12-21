# 🐴 Installateur EVANA

![Linux](https://img.shields.io/badge/Linux-x86__64-0A7BFF) ![Windows](https://img.shields.io/badge/Windows-x86__64-0A7BFF) ![macOS](https://img.shields.io/badge/macOS-Intel%20%2B%20Apple%20Silicon-0A7BFF) ![Rust](https://img.shields.io/badge/Rust-installateur-081E44)

Un seul code Rust, un exécutable par système. Chaque exécutable embarque **Python + EVANA** : installation 100 % hors ligne, sans droits administrateur.

## 📦 Ce qu'il fait

| Action | Détail |
|---|---|
| Installer | copie Python + EVANA, crée la commande `evana`, l'ajoute au PATH |
| Déjà installé et identique | ne fait rien et le dit |
| Version différente | propose « Mettre à jour » |
| Désinstaller | retire dossier, commande et PATH, rien d'autre |

## 📍 Emplacements

| Système | Dossier | PATH |
|---|---|---|
| 🐧 Linux / 🍎 macOS | `~/.local/share/evana` | commande dans `~/.local/bin`, bloc dans `.profile` et `.zshrc`/`.bashrc` |
| 🪟 Windows | `%LOCALAPPDATA%\Programs\EVANA` | dossier `bin` ajouté au PATH utilisateur |

## ⌨️ Options (terminal)

`--cli` `--yes` `--dir DOSSIER` `--no-path` `--no-tests` `--force` `--uninstall` `--help`

## 🔨 Construire à la main (Linux)

```bash
cd INSTALLATEUR
mkdir -p payload
# archive Python « install_only » de python-build-standalone → payload/py.tar.gz
python3 fabriquer_payload.py .. payload/py.tar.gz
cargo build --release
```

À refaire à chaque changement d'EVANA : le contenu est figé dans l'exécutable.

## 🤖 Construire pour les 3 systèmes

Le workflow GitHub Actions `installateur.yml` (à placer dans `.github/workflows/` **sur GitHub**, jamais sur Nest) construit tout. Lancement : onglet *Actions* → *Installateur* → *Run workflow*.

## ⚠️ Avertissements à l'ouverture

Les exécutables ne sont pas signés : Windows (SmartScreen) et macOS (Gatekeeper) affichent un avertissement la première fois.
