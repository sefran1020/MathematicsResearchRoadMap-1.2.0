#!/usr/bin/env sh
set -eu
paquete=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
for interprete in python3 python; do
    if command -v "$interprete" >/dev/null 2>&1 && "$interprete" -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)' >/dev/null 2>&1; then
        exec "$interprete" "$paquete/instalar.py" "$@"
    fi
done
printf '%s\n' 'Instale Python 3.8 o posterior desde python.org y vuelva a ejecutar.' >&2
exit 1
