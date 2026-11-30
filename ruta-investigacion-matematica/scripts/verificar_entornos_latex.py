#!/usr/bin/env python3
"""Detecta declaraciones de formato que se escapan del bloque donde se usan.

En LaTeX hay dos clases de comandos de formato:

    Con argumento   \\textbf{...}  \\textit{...}   afectan solo a su contenido.
    Declaraciones   \\footnotesize  \\small  \\itshape  \\bfseries
                    \\renewcommand{\\baselinestretch}{...}
                    valen desde donde aparecen hasta el final del GRUPO que las
                    contiene. Si no hay grupo, el grupo es el documento entero.

Una declaracion suelta en el cuerpo cambia el interlineado o el tamano de todo
lo que viene despues. El sintoma tipico: se anade una tabla y el texto posterior
se desplaza o cambia de interlineado sin motivo aparente.

La solucion es ponerla dentro del entorno al que pertenece -table, figure,
spacing- o dentro de un grupo { ... }.

Uso:
    python verificar_entornos_latex.py ARCHIVO.tex
    python verificar_entornos_latex.py main.tex --detalle

Codigos de salida:
    0  ninguna declaracion se escapa
    1  hay declaraciones fuera de un entorno
    2  error de uso

Solo biblioteca estandar de Python 3.8+.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple

# Entornos que acotan de verdad una declaracion de formato.
#
# NO estan itemize, enumerate, description, quote ni abstract. Tecnicamente son
# grupos, pero son estructurales: una declaracion suelta dentro de un itemize se
# propaga al resto de la lista, y en la plantilla del proyecto el cuerpo entero
# vive dentro de un itemize. Contarlos como acotamiento haria que el detector no
# encontrase nunca nada.
ENTORNOS = (
    "table", "table*", "figure", "figure*", "tabular", "tabularx", "longtable",
    "center", "flushleft", "flushright", "spacing", "minipage",
    "ganttchart", "textblock", "verbatim", "lstlisting", "tikzpicture",
)

# Declaraciones que se propagan hasta el final del grupo.
DECLARACIONES = (
    "tiny", "scriptsize", "footnotesize", "small", "normalsize", "large",
    "Large", "LARGE", "huge", "Huge", "itshape", "bfseries", "slshape",
    "scshape", "ttfamily", "sffamily", "rmfamily", "upshape", "mdseries",
    "em", "raggedright", "raggedleft", "centering",
)

RE_DECL = re.compile(r"\\(" + "|".join(DECLARACIONES) + r")(?![a-zA-Z])")
RE_STRETCH = re.compile(r"\\renewcommand\s*\{\s*\\baselinestretch\s*\}")
RE_BEGIN = re.compile(r"\\begin\s*\{([^}]+)\}")
RE_END = re.compile(r"\\end\s*\{([^}]+)\}")


def sin_comentario(linea: str) -> str:
    """Quita el comentario de una linea, respetando \\% escapado."""
    salida = []
    i = 0
    while i < len(linea):
        c = linea[i]
        if c == "\\" and i + 1 < len(linea):
            salida.append(linea[i : i + 2])
            i += 2
            continue
        if c == "%":
            break
        salida.append(c)
        i += 1
    return "".join(salida)


def leer(ruta: Path) -> List[str]:
    for codec in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            texto = ruta.read_text(encoding=codec)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover
        raise SystemExit(f"ERROR: no se pudo decodificar {ruta}")
    return texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def analizar(lineas: List[str]) -> Tuple[List[Tuple[int, str, str]], int]:
    """Devuelve (fugas, revisadas). Una fuga es (linea, declaracion, texto).

    Una declaracion esta acotada si en el punto donde aparece hay al menos un
    entorno abierto de los que forman grupo, o al menos una llave abierta -por
    ejemplo dentro del argumento de un comando como \tb{...}{...}{...}{...}-.
    """
    fugas: List[Tuple[int, str, str]] = []
    dentro_documento = False
    profundidad = 0
    llaves = 0
    revisadas = 0

    for numero, cruda in enumerate(lineas, 1):
        linea = sin_comentario(cruda)

        if not dentro_documento:
            if "\\begin{document}" in linea:
                dentro_documento = True
            continue

        definicion = "\\newcommand" in linea or "\\renewcommand" in linea

        # Eventos ordenados por posicion: hay que conocer el estado exacto en el
        # punto de cada declaracion, no al final de la linea.
        eventos = []
        for m in RE_DECL.finditer(linea):
            eventos.append((m.start(), "decl", m.group(1)))
        for m in RE_STRETCH.finditer(linea):
            eventos.append((m.start(), "decl", "baselinestretch"))
        for m in RE_BEGIN.finditer(linea):
            if m.group(1) in ENTORNOS:
                eventos.append((m.start(), "abre", m.group(1)))
        for m in RE_END.finditer(linea):
            if m.group(1) in ENTORNOS:
                eventos.append((m.start(), "cierra", m.group(1)))
        for i, c in enumerate(linea):
            if c in "{}" and not (i > 0 and linea[i - 1] == "\\"):
                eventos.append((i, "llave", c))
        eventos.sort()

        for _, clase, dato in eventos:
            if clase == "decl":
                revisadas += 1
                # Dentro de la definicion de un comando, una declaracion ya esta
                # acotada por las llaves de la propia definicion. La excepcion es
                # el propio \renewcommand{\baselinestretch}{...}, que ES la
                # declaracion que buscamos y no la definicion de un comando nuevo.
                exenta = definicion and dato != "baselinestretch"
                if profundidad == 0 and llaves == 0 and not exenta:
                    fugas.append((numero, dato, cruda.strip()))
            elif clase == "abre":
                profundidad += 1
            elif clase == "cierra":
                profundidad = max(0, profundidad - 1)
            else:
                llaves = llaves + 1 if dato == "{" else max(0, llaves - 1)

    return fugas, revisadas


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Detecta declaraciones de formato fuera de un entorno.",
    )
    parser.add_argument("archivo", type=Path, help="archivo .tex a revisar")
    parser.add_argument(
        "--detalle",
        action="store_true",
        help="muestra la linea completa de cada hallazgo",
    )
    args = parser.parse_args()

    if not args.archivo.is_file():
        print(f"ERROR: no se encontro {args.archivo}", file=sys.stderr)
        return 2

    fugas, revisadas = analizar(leer(args.archivo))

    print(f"Archivo : {args.archivo}")
    print()

    if not fugas:
        print("OK  Ninguna declaracion de formato se escapa de su bloque.")
        return 0

    print(f"FALLO  {len(fugas)} declaracion(es) fuera de un entorno.")
    print()
    for numero, decl, texto in fugas:
        print(f"   linea {numero:>5}  \\{decl}")
        if args.detalle:
            print(f"              {texto}")
    print()
    print(
        "Una declaracion suelta vale hasta el final del documento: cambia el\n"
        "tamano o el interlineado de todo lo que viene despues. Metela dentro\n"
        "del entorno al que pertenece -table, figure, spacing- o de un grupo\n"
        "{ ... }. No la 'restaures' a mano despues: ese patron se rompe en\n"
        "cuanto alguien copia el bloque o borra la linea de restauracion.\n"
        "Ver la referencia 22 (proyecto) o la 23 (informe final)."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
