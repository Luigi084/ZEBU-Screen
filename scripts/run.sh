#!/bin/sh
# Lancé par xinit : une seule application, sans bureau ni mise en veille de X11.
cd "$(dirname "$0")/.." || exit 1

# Mise à jour qui ne démarre pas : au 3e essai, on remet la version précédente.
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/zebu-screen"
if [ -f "$STATE/maj-en-cours" ]; then
  if [ "$(grep -c essai "$STATE/maj-en-cours")" -ge 2 ]; then
    OLD="$(head -n 1 "$STATE/maj-en-cours")"
    git rev-parse HEAD > "$STATE/maj-refusee"
    git reset --hard --quiet "$OLD" && echo "Mise à jour refusée, retour à $OLD"
    rm -f "$STATE/maj-en-cours"
  else
    echo essai >> "$STATE/maj-en-cours"
  fi
fi

xset -dpms 2>/dev/null; xset s off 2>/dev/null
# Rendu logiciel par défaut : aucun pilote 3D requis, seules les zones modifiées sont redessinées.
export QT_QUICK_BACKEND="${QT_QUICK_BACKEND-software}"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
exec "${ZEBU_PYTHON:-/usr/bin/python3}" zebu_screen.py
