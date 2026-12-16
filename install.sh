#!/bin/bash
# Installe ZEBU Screen à côté de KlipperScreen, sans rien y changer.
#   ./install.sh [--name "Nom affiché"] [--theme orange|orange-clair|atelier|clair|carbone-vert|vert-clair|carbone|rouge-clair|cobalt]
#   ./install.sh --uninstall
set -e
fr=; case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}$(cat /etc/timezone 2>/dev/null)" in fr*|*Europe/Paris) fr=1 ;; esac
m() { if [ -n "$fr" ]; then echo "$1"; else echo "$2"; fi; }
DIR="$(cd "$(dirname "$0")" && pwd)"
ME="$(id -un)"
CONF="$HOME/.config/zebu-screen"
[ "$ME" = root ] && { m "Lancez ce script avec l'utilisateur de Klipper, pas en root." "Run this script as the Klipper user, not root."; exit 1; }

NAME="$(hostname)"; THEME=atelier
while [ $# -gt 0 ]; do
  case "$1" in
    --name) NAME="$2"; shift 2 ;;
    --theme) THEME="$2"; shift 2 ;;
    --uninstall)
      [ -x /usr/local/bin/zebu-screen ] && /usr/local/bin/zebu-screen retour || true
      sudo rm -f /etc/systemd/system/zebu-screen.service /usr/local/bin/zebu-screen \
        /etc/polkit-1/rules.d/50-zebu-screen.rules /etc/polkit-1/localauthority/50-local.d/50-zebu-screen.pkla
      sudo systemctl daemon-reload
      m "ZEBU Screen retiré. Vos réglages restent dans $CONF et le programme dans $DIR." "ZEBU Screen removed. Your settings stay in $CONF and the program in $DIR."
      exit 0 ;;
    *) m "Option inconnue : $1" "Unknown option: $1"; exit 1 ;;
  esac
done
[ -f "$DIR/themes/$THEME.json" ] || { m "Thème inconnu : $THEME" "Unknown theme: $THEME"; exit 1; }

m "== Paquets" "== Packages"
# seulement ce qui manque : on ne met à jour aucun paquet déjà en place
MISSING=()
for p in python3-pyqt5 python3-pyqt5.qtquick python3-websocket qml-module-qtquick2 \
         qml-module-qtquick-window2 xinit x11-xserver-utils xserver-xorg-core xserver-xorg-input-libinput; do
  dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'ok installed' || MISSING+=("$p")
done
if [ ${#MISSING[@]} -gt 0 ]; then
  m "à installer : ${MISSING[*]}" "to install: ${MISSING[*]}"
  sudo apt-get update -qq || m "(liste des paquets non rafraîchie, on continue)" "(package list not refreshed, carrying on)"
  sudo apt-get install -y --no-install-recommends --no-upgrade "${MISSING[@]}"
else
  m "tout est déjà là" "nothing missing"
fi

m "== Vérification" "== Checking"
python3 -c "import sys; sys.path.insert(0, '$DIR'); import zscreen.app, zscreen.printer; print('ok')"

m "== Réglages" "== Settings"
mkdir -p "$CONF/themes" "$CONF/pages"
if [ ! -s "$CONF/config.json" ]; then
  NAME="$NAME" THEME="$THEME" python3 - "$CONF/config.json" <<'P'
import json, os, sys
json.dump({"printers": [{"name": os.environ["NAME"], "host": "127.0.0.1", "port": 7125}],
           "theme": os.environ["THEME"]},
          open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
P
else
  m "réglages existants conservés" "existing settings kept"
fi

STATE="${XDG_STATE_HOME:-$HOME/.local/state}/zebu-screen"
mkdir -p "$STATE"
cp "$DIR/INSTALL_LEVEL" "$STATE/niveau-installation"
rm -f "$STATE/maj-refusee" "$STATE/maj-en-cours"

echo "== Service"
GROUPS_LINE=""
getent group klipperscreen >/dev/null && GROUPS_LINE="SupplementaryGroups=klipperscreen"
# X doit pouvoir être lancé par un service (déjà fait si KlipperScreen est installé)
if [ ! -f /etc/X11/Xwrapper.config ] || ! grep -q '^allowed_users=anybody' /etc/X11/Xwrapper.config; then
  [ -f /etc/X11/Xwrapper.config ] && sudo cp -n /etc/X11/Xwrapper.config /etc/X11/Xwrapper.config.avant-zebu
  printf 'allowed_users=anybody\nneeds_root_rights=yes\n' | sudo tee /etc/X11/Xwrapper.config >/dev/null
fi
chmod +x "$DIR/scripts/run.sh" "$DIR/scripts/zebu-screen"
sudo tee /etc/systemd/system/zebu-screen.service >/dev/null <<U
[Unit]
Description=ZEBU Screen, Klipper touch interface
Wants=dbus.socket systemd-logind.service
After=systemd-user-sessions.service plymouth-quit-wait.service dbus.socket systemd-logind.service moonraker.service
ConditionPathExists=/dev/tty0
# un seul des deux occupe l'écran ; KlipperScreen ne reprend la main qu'après 12 échecs en 3 minutes
# (au démarrage de la machine, l'affichage peut mettre un moment à être disponible)
Conflicts=KlipperScreen.service
After=KlipperScreen.service
OnFailure=KlipperScreen.service
StartLimitIntervalSec=180
StartLimitBurst=12

[Service]
Type=simple
Restart=always
RestartSec=3
User=$ME
$GROUPS_LINE
WorkingDirectory=$DIR
# « - » : xinit signale toujours une erreur quand on l'arrête ; sans lui, un simple redémarrage du service
# passerait pour un plantage et rendrait l'écran à KlipperScreen
ExecStart=-/usr/bin/xinit $DIR/scripts/run.sh
ExecStartPost=-+/usr/bin/chvt 7
UtmpIdentifier=tty7
UtmpMode=user
PAMName=login
TTYPath=/dev/tty7
TTYReset=yes
TTYVHangup=yes
TTYVTDisallocate=yes

[Install]
WantedBy=multi-user.target
U
# régler le Wi-Fi depuis l'écran : droit donné à cet utilisateur seulement, pour le réseau seulement
if [ -d /usr/share/polkit-1 ] || [ -d /etc/polkit-1 ]; then
  sudo mkdir -p /etc/polkit-1/rules.d
  sudo tee /etc/polkit-1/rules.d/50-zebu-screen.rules >/dev/null <<P
polkit.addRule(function (action, subject) {
  if (subject.user == "$ME" && action.id.indexOf("org.freedesktop.NetworkManager.") == 0) return polkit.Result.YES;
});
P
  if [ -d /etc/polkit-1/localauthority ]; then   # polkit d'avant 0.106 (Ubuntu 22.04, Debian 11)
    sudo mkdir -p /etc/polkit-1/localauthority/50-local.d
    printf '[ZEBU Screen Wi-Fi]\nIdentity=unix-user:%s\nAction=org.freedesktop.NetworkManager.*\nResultAny=yes\nResultInactive=yes\nResultActive=yes\n' "$ME" |
      sudo tee /etc/polkit-1/localauthority/50-local.d/50-zebu-screen.pkla >/dev/null
  fi
fi

sudo install -m 755 "$DIR/scripts/zebu-screen" /usr/local/bin/zebu-screen
sudo systemctl daemon-reload
# Armbian et Orange Pi gardent les écritures en mémoire jusqu'à 10 min : une coupure viderait les fichiers
sync

m "Installé. Commandes : zebu-screen essai | garder | retour | journal" \
  "Installed. Commands: zebu-screen try | keep | revert | log"
