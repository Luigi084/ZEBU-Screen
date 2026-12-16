#!/bin/bash
# Installation ou mise à jour de ZEBU Screen en une commande :
#   curl -fsSL https://raw.githubusercontent.com/Luigi084/ZEBU-Screen/main/get.sh | bash
# Options transmises à install.sh :  … | bash -s -- --name "Mon imprimante" --theme vert-clair
set -e
fr=; case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}$(cat /etc/timezone 2>/dev/null)" in fr*|*Europe/Paris) fr=1 ;; esac
m() { if [ -n "$fr" ]; then echo "$1"; else echo "$2"; fi; }
main() {                                # tout est lu avant d'être exécuté, même si la connexion coupe
  local repo="${ZEBU_REPO:-https://github.com/Luigi084/ZEBU-Screen.git}" dir="$HOME/ZEBU-Screen"
  [ "$(id -u)" = 0 ] && { m "Lancez cette commande avec l'utilisateur de Klipper, sans sudo." "Run this command as the Klipper user, without sudo."; exit 1; }
  command -v apt-get >/dev/null || { m "Il faut un système Debian, Raspberry Pi OS, Ubuntu ou Armbian." "Debian, Raspberry Pi OS, Ubuntu or Armbian is required."; exit 1; }
  command -v git >/dev/null || { sudo apt-get update -qq; sudo apt-get install -y --no-install-recommends git; }
  # copie abîmée par une coupure de courant : on la met de côté et on repart d'une copie neuve
  if [ -d "$dir" ] && ! { git -C "$dir" status && git -C "$dir" fsck --no-dangling; } >/dev/null 2>&1; then
    mv "$dir" "$dir.abime.$(date +%s)"
  fi
  if [ -d "$dir/.git" ]; then
    m "== Mise à jour de $dir" "== Updating $dir"
    git -C "$dir" fetch --quiet origin main
    git -C "$dir" merge --ff-only --quiet origin/main || {
      m "Des fichiers de $dir ont été modifiés à la main : mise à jour arrêtée, rien n'a changé." "Files in $dir were edited by hand: update stopped, nothing changed."; exit 1; }
  else
    m "== Téléchargement" "== Downloading"
    git clone --quiet --branch main "$repo" "$dir"
  fi
  "$dir/install.sh" "$@"
  if [ "$(systemctl is-active zebu-screen 2>/dev/null)" = active ]; then
    /usr/local/bin/zebu-screen relancer && m "ZEBU Screen relancé." "ZEBU Screen restarted."
  else
    /usr/local/bin/zebu-screen essai
    m "Pour l'adopter : zebu-screen garder     Pour revenir : zebu-screen retour" "To keep it: zebu-screen keep     To go back: zebu-screen revert"
  fi
}
main "$@"
