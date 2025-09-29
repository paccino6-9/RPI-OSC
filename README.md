# rpi-osc

Passerelle Raspberry Pi USB ➜ OSC. Le Pi lit n'importe quel clavier, joystick ou gamepad USB reconnu par Linux et envoie des messages Open Sound Control via `python-osc`.

## Fonctionnalités
- Détection des périphériques `/dev/input` via `evdev` (clavier, gamepad, joystick)
- Mapping totalement configurable (JSON) touche/bouton/axe vers adresses OSC
- Envoi multi-destinations (plusieurs IP/ports) avec logs détaillés
- CLI modulaire (`list`, `run`, `test-osc`) + scripts d'installation/exécution
- Script systemd pour lancement automatique au démarrage
- Tests unitaires pour la configuration et le mapping

## Matériel & prérequis
- Raspberry Pi (ou autre SBC Linux) avec Python 3.9+
- Périphérique USB reconnu par le kernel (`/dev/input/event*`)
- Accès réseau vers la machine qui recevra l'OSC
- Paquets système recommandés :
  ```bash
  sudo apt update && sudo apt install -y python3-venv python3-dev libevdev-dev build-essential
  ```

## Installation rapide
1. **Cloner ou copier** ce dossier sur le Pi
   ```bash
   git clone <repo> rpi_osc
   cd rpi_osc
   ```

2. **Installer les dépendances Python**
   ```bash
   ./scripts/setup.sh
   ```
   - Crée la venv `.venv`
   - Installe `python-osc`, `evdev`, `pytest`
   - Rappelle les paquets système utiles

3. **Détecter les périphériques disponibles**
   ```bash
   ./scripts/run.sh list
   ```
   Note le chemin `/dev/input/eventX` correspondant au périphérique (ex: `event4`).

4. **Tester le pont OSC en direct**
   ```bash
   ./scripts/run.sh run --profile keyboard_default --device /dev/input/event4
   ```
   - Ajoute `--log-level DEBUG` pour voir les messages OSC envoyés
   - Termine avec `Ctrl+C`

5. **Envoyer un ping manuellement**
   ```bash
   ./scripts/run.sh test-osc --profile keyboard_default --address /ping --value 1
   ```

## Configuration (`config.json`)
Le fichier se compose de destinations OSC par défaut et d'une liste de profils. Exemple :
```json
{
  "default_destinations": [{"host": "192.168.0.56", "port": 8000}],
  "profiles": [
    {
      "name": "keyboard_default",
      "match": {
        "type": "keyboard",
        "name": "Keyboard",
        "device_path": "/dev/input/event4"
      },
      "mapping": {
        "KEY_SPACE": "/Keyboard/space",
        "KEY_A": "/Keyboard/q"
      }
    }
  ]
}
```

### Champs principaux
- `default_destinations`: liste d'hôtes/ports (le PC cible par ex. `192.168.0.56:8000`)
- `profiles`: un profil par périphérique
  - `match.type`: `keyboard`, `gamepad`, `joystick` ou `mouse`
  - `match.name`: filtrage partiel sur le nom du périphérique (`list` aide à trouver)
  - `match.device_path`: verrouille un `eventX` précis (utile pour les claviers multi-interfaces)
  - `mapping`: dictionnaire `CODE_EVDEV` → adresse OSC ou objet détaillé

### Options de mapping avancées
```json
"ABS_X": {
  "address": "/Gamepad/AxisX",
  "scale": 0.001,
  "type": "float",
  "offset": 0.0
}
```
- `value`: force une valeur constante
- `scale`: multiplie la valeur brute
- `offset`: ajoute un décalage
- `type`: `auto` (défaut), `bool`, `int`, `float`

Le profil `keyboard_default` fourni mappe toutes les touches d'un clavier AZERTY : lettres, chiffres, pavé numérique, touches multimédia, etc.

## Scripts utilitaires
| Script | Rôle |
| ------ | ---- |
| `scripts/setup.sh` | Crée la venv et installe les dépendances |
| `scripts/run.sh`   | Active la venv et exécute la CLI (`./scripts/run.sh <commande>`) |
| `scripts/install-service.sh` | Génère/installe un service systemd (sudo requis) |
| `scripts/publish.sh` | Initialise le dépôt git local et pousse vers le remote |

### CLI via `run.sh`
```bash
./scripts/run.sh list
./scripts/run.sh run --profile keyboard_default --device /dev/input/event4
./scripts/run.sh run --profile keyboard_default --log-level DEBUG
./scripts/run.sh test-osc --profile keyboard_default --address /ping --value 1
```
Les arguments après `run.sh` correspondent directement aux sous-commandes de `rpi_osc.cli`.

## Lancement automatique (systemd)
Le script `scripts/install-service.sh` crée et active une unité `rpi-osc.service` qui démarre au boot.

### Installation
```bash
sudo apt install -y python3-venv python3-dev libevdev-dev build-essential  # si pas déjà fait
./scripts/setup.sh
./scripts/install-service.sh --device /dev/input/event4 --profile keyboard_default
```
Options disponibles :
- `--profile NAME`
- `--device /dev/input/eventX`
- `--config /chemin/config.json`
- `--user pi`
- `--service-name mon-service`

### Gestion du service
```bash
sudo systemctl status rpi-osc
sudo systemctl restart rpi-osc
sudo systemctl disable --now rpi-osc
```
Le service appelle :
```
/bin/bash -lc 'source /path/.venv/bin/activate && export PYTHONPATH=/path/src && python -m rpi_osc.cli --config /path/config.json run --profile …'
```

## Publication du projet sur ton dépôt git
1. Crée un dépôt vide (ex : GitHub) et récupère l'URL SSH/HTTPS.
2. Lances `./scripts/publish.sh` (optionnellement en passant l'URL : `./scripts/publish.sh git@github.com:paccino6-9/RPI-OSC.git`).
   - Le script effectue `git init`, configure le remote `origin`, commite les fichiers et pousse sur la branche `main`.
   - Assure-toi que `git config --global user.name` et `user.email` sont définis avant le commit.
3. Les prochains `git add/commit/push` se font normalement.

## Déploiement sur un autre Raspberry Pi
1. Copier le dossier (`git clone` ou `scp -r`)
2. Installer les paquets APT recommandés
3. Lancer `./scripts/setup.sh`
4. Adapter `config.json` (destinations IP/port, profil, device_path)
5. Tester `./scripts/run.sh run ...`
6. Optionnel : `./scripts/install-service.sh` pour l'autostart

## Résolution de problèmes
- **Permission denied sur `/dev/input`** : ajouter l'utilisateur au groupe `input` (`sudo usermod -a -G input <user>`), se reconnecter ou lancer avec `sudo`
- **`evdev` ne compile pas** : vérifier l'installation de `build-essential`, `python3-dev`, `libevdev-dev`
- **Rien ne s'affiche** : lancer avec `--log-level DEBUG`, confirmer que le bon `eventX` est utilisé (via `./scripts/run.sh list` ou `sudo evtest /dev/input/eventX`)
- **Pas d'OSC reçu** : tester `./scripts/run.sh test-osc ...`, vérifier IP/port côté PC cible (pare-feu)

## Tests & développement
```bash
source .venv/bin/activate
pytest
```
Code organisé dans `src/rpi_osc/`. Les modules principaux :
- `config.py` : chargement/validation JSON
- `devices.py` : découverte et lecture des events
- `mapper.py` : conversion vers OSC
- `osc.py` : broadcast UDP
- `cli.py` : interface en ligne de commande

## Licence
Projet fourni tel quel. Ajoute la licence de ton choix si tu le redistribues.
# RPI-OSC
