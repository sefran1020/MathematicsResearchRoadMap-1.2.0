#!/usr/bin/env python3
"""Create a mathematics research workspace."""
import argparse
from pathlib import Path
import re
import shutil
import sys

sys.dont_write_bytecode = True
from instalar import instalar


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nombre", nargs="?", help="Name of a new project folder")
    parser.add_argument("--destination", "--destino", dest="destino", type=Path, help="Parent directory (default: proyectos/ beside the package)")
    args = parser.parse_args()
    if sys.version_info < (3, 8):
        parser.error("Python 3.8 or later is required.")
    nombre = args.nombre if args.nombre is not None else input("New project name: ")
    if not re.fullmatch(r"[\w][\w .-]{0,99}", nombre, flags=re.UNICODE) or nombre.endswith((".", " ")):
        parser.error("Use 1 to 100 letters, digits, spaces, hyphens or periods. End with a letter or digit, and omit path separators.")
    if nombre.split(".")[0].upper() in {"CON", "PRN", "AUX", "NUL", *("COM%d" % n for n in range(1, 10)), *("LPT%d" % n for n in range(1, 10))}:
        parser.error("This name is reserved by Windows.")
    paquete = Path(__file__).resolve().parent
    padre = (args.destino or paquete / "proyectos").resolve()
    objetivo = padre / nombre
    componentes = ["ruta-investigacion-matematica", "plantilla", "plantilla-informe", "BIBLIOGRAFIA-MATEMATICA.bib", "PROTOCOLO.md"]
    for componente in componentes:
        if not (paquete / componente).exists():
            parser.error("Paquete incompleto: falta " + componente)
    if not (paquete / componentes[0] / "SKILL.md").is_file():
        parser.error("Paquete incompleto: falta SKILL.md")
    if objetivo.exists() or objetivo.is_symlink():
        parser.error("The project folder already exists: " + str(objetivo))
    padre.mkdir(parents=True, exist_ok=True)
    objetivo.mkdir()  # Creación exclusiva: falla si otro proceso creó el destino.
    instalar(paquete / componentes[0], objetivo)
    shutil.copytree(paquete / "plantilla", objetivo / "proyecto")
    shutil.copytree(paquete / "plantilla-informe", objetivo / "informe")
    shutil.copy2(paquete / "plantilla" / "main.tex", objetivo / "proyecto" / ".plantilla-base.tex")
    shutil.copy2(paquete / "plantilla-informe" / "plantillaTesisFinal.tex", objetivo / "informe" / ".plantilla-base.tex")
    shutil.copy2(paquete / "BIBLIOGRAFIA-MATEMATICA.bib", objetivo / "BIBLIOGRAFIA-MATEMATICA.bib")
    shutil.copy2(paquete / "PROTOCOLO.md", objetivo / "PROTOCOLO.md")
    for carpeta in ["Literatura recuperada", "Antecedentes investigativos", "Referencias bibliográficas", "Bitacora", "Codigo", "Resultados"]:
        (objetivo / carpeta).mkdir()
    registros = (paquete / componentes[0] / "assets" / "registro-trabajo.md").read_text(encoding="utf-8")
    for nombre_registro, lenguaje in [("ESTADO.md", "markdown"), ("matriz-trazabilidad.csv", "csv"),
                                     ("registro-afirmaciones.csv", "csv")]:
        contenido = registros.split("## " + nombre_registro, 1)[1].split("```" + lenguaje + "\n", 1)[1]
        (objetivo / nombre_registro).write_text(contenido.split("```", 1)[0], encoding="utf-8")
    for instructions, host in [("AGENTS.md", ".agents"), ("CLAUDE.md", ".claude")]:
        (objetivo / instructions).write_text(
            "# Mathematics research\n\n"
            "Read PROTOCOLO.md and ESTADO.md. Use the local skill at "
            f"{host}/skills/ruta-investigacion-matematica/SKILL.md. "
            "For a first thesis, begin with a small case the student can attempt. "
            "Apply the cumulative reviews and record the student's explanations and decisions.\n",
            encoding="utf-8")
    (objetivo / "LEEME.md").write_text(
        "# Mathematics research workspace\n\n"
        "Start with ESTADO.md and PROTOCOLO.md. For a first undergraduate thesis, "
        "read the skill's guide 34 and choose a manageable first problem.\n\n"
        "- Proposal: proyecto/main.tex.\n"
        "- Final report: informe/plantillaTesisFinal.tex.\n"
        "- Traceability: matriz-trazabilidad.csv and registro-afirmaciones.csv.\n",
        encoding="utf-8")
    print("Project created: " + str(objetivo))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, EOFError, ValueError) as exc:
        print("No se pudo completar el proyecto: " + str(exc) + ". Si quedó una carpeta parcial, revísela; no se borró automáticamente.", file=sys.stderr)
        raise SystemExit(1)
