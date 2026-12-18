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
# Rendu : GPU quand un vrai pilote 3D est présent (Pi 4 / Pi 5 : v3d), sinon logiciel,
# qui marche partout sans pilote. Le rendu logiciel coûte cher en CPU dès qu'une animation tourne
# (vague d'impression) et peut gêner Klipper sur un Pi 4.
# Forcer un mode : QT_QUICK_BACKEND=software (logiciel) ou QT_QUICK_BACKEND= (GPU) dans le service.
if [ -z "${QT_QUICK_BACKEND+x}" ] && [ -f "$STATE/gpu-refuse" ]; then
  export QT_QUICK_BACKEND=software; echo "Rendu : logiciel (le GPU a fait planter un démarrage ; rm $STATE/gpu-refuse pour réessayer)"
fi
if [ -z "${QT_QUICK_BACKEND+x}" ]; then
  gpu=""
  for d in "${ZEBU_DRM:-/sys/class/drm}"/renderD*/device/driver; do
    [ -e "$d" ] || continue
    case "$(basename "$(readlink -f "$d")")" in
      v3d|i915|xe|amdgpu|radeon) gpu=1 ;;
      panfrost|panthor|lima|etnaviv|msm)   # pilote noyau présent : vérifier que Mesa l'utilise vraiment
        if command -v glxinfo >/dev/null 2>&1 && glxinfo -B 2>/dev/null | grep -q "renderer string" \
           && ! glxinfo -B 2>/dev/null | grep -qiE "llvmpipe|softpipe"; then gpu=1; fi ;;
    esac
  done
  if [ -n "$gpu" ]; then unset QT_QUICK_BACKEND; echo "Rendu : GPU"
  else export QT_QUICK_BACKEND=software; echo "Rendu : logiciel"; fi
fi
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
PY="${ZEBU_PYTHON:-/usr/bin/python3}"
[ -n "$gpu" ] || exec "$PY" zebu_screen.py
# GPU : s'il fait planter le démarrage, le suivant se fait en logiciel (pas d'écran noir en boucle)
t0=$(date +%s)
"$PY" zebu_screen.py
rc=$?
if [ "$rc" -ne 0 ] && [ $(( $(date +%s) - t0 )) -lt 20 ]; then
  mkdir -p "$STATE" && echo "code $rc" > "$STATE/gpu-refuse" && sync
  echo "Rendu GPU en échec (code $rc) : le prochain démarrage sera en rendu logiciel"
fi
exit "$rc"
