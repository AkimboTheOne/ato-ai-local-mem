#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
VERSION_CHECK='import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'
PYTHON=()
PYTHON_FOUND=0

for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "$VERSION_CHECK" >/dev/null 2>&1; then
    PYTHON=("$candidate")
    PYTHON_FOUND=1
    break
  fi
done

if [ "$PYTHON_FOUND" -eq 0 ] && command -v py >/dev/null 2>&1 && py -3 -c "$VERSION_CHECK" >/dev/null 2>&1; then
  PYTHON=(py -3)
  PYTHON_FOUND=1
fi

if [ "$PYTHON_FOUND" -eq 0 ]; then
  printf '%s\n' 'Se requiere Python 3.11 o posterior (python3, python o py -3).' >&2
  exit 2
fi

printf '%s\n' 'local-mem — asistente de instalación' '' '1) Instalar' '2) Actualizar' 'q) Salir'
while true; do
  read -r -p 'Elige una opción: ' choice
  case "$choice" in
    1) operation=install; break ;;
    2) operation=update; break ;;
    q|Q) exit 0 ;;
    *) printf '%s\n' 'Opción no válida; elige 1, 2 o q.' ;;
  esac
done

read -r -p 'Ruta del proyecto anfitrión: ' project
if [ -z "$project" ]; then
  printf '%s\n' 'Indica la ruta del proyecto anfitrión.' >&2
  exit 2
fi
case "$project" in
  '~') project="${HOME:?}/" ;;
  '~/'*) project="${HOME:?}/${project#~/}" ;;
esac

read -r -p 'Directorio padre de skills [predeterminado: .agents/skills]: ' skills_dir
script="$SCRIPT_DIR/scripts/$operation.py"
args=("$script" "$project" --apply)
if [ -n "$skills_dir" ]; then
  case "$skills_dir" in
    '~') skills_dir="${HOME:?}/" ;;
    '~/'*) skills_dir="${HOME:?}/${skills_dir#~/}" ;;
  esac
  case "$skills_dir" in
    /*) ;;
    *) skills_dir="${project%/}/$skills_dir" ;;
  esac
  args+=(--skills-dir "$skills_dir")
fi

"${PYTHON[@]}" "${args[@]}"
