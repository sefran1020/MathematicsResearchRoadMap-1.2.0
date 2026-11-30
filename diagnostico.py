#!/usr/bin/env python3
"""Diagnostico local sin descargas ni modificaciones."""
import hashlib
from pathlib import Path
import platform
import shutil
import sys


def main():
    paquete = Path(__file__).resolve().parent
    correcto = sys.version_info >= (3, 8)
    print("Sistema: " + platform.system() + " " + platform.machine())
    print("Python: " + platform.python_version() + (" [OK]" if correcto else " [requiere >=3.8]"))
    for nombre in ["instalar.py", "crear_proyecto.py", "ruta-investigacion-matematica/SKILL.md",
                   "plantilla/main.tex", "plantilla-informe/plantillaTesisFinal.tex", "BIBLIOGRAFIA-MATEMATICA.bib"]:
        existe = (paquete / nombre).is_file()
        print(("OK: " if existe else "FALTA: ") + nombre)
        correcto = correcto and existe
    manifest = paquete / "MANIFIESTO.sha256"
    if manifest.exists():
        revisados = 0
        for linea in manifest.read_text(encoding="utf-8").splitlines():
            esperado, relativo = linea.split("  ", 1)
            archivo = (paquete / relativo).resolve()
            try:
                archivo.relative_to(paquete)
            except ValueError:
                print("MANIFIESTO INVALIDO: " + relativo)
                correcto = False
                continue
            if not archivo.is_file() or hashlib.sha256(archivo.read_bytes()).hexdigest() != esperado:
                print("FALTA O CAMBIO: " + relativo)
                correcto = False
            revisados += 1
        print("Archivos del manifiesto comprobados: " + str(revisados))
    else:
        print("Sin manifiesto: carpeta de trabajo; el ZIP de distribucion si lo incluye.")
    print("Herramientas opcionales para esta instalacion:")
    for comando in ["claude", "codex", "antigravity", "pdflatex", "xelatex", "biber"]:
        print("  " + comando + ": " + (shutil.which(comando) or "no detectado en PATH (no confirma ausencia de la app)"))
    print("Para compilar el informe: Times New Roman instalada; compruebelo en su sistema.")
    print("El diagnostico no inicia sesion ni comprueba planes, cuotas o reconocimiento dentro de las apps.")
    print("Paquete correcto." if correcto else "Hay requisitos o archivos pendientes.")
    return 0 if correcto else 1


if __name__ == "__main__":
    sys.exit(main())
