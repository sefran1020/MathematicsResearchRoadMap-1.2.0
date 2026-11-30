#!/usr/bin/env python3
"""Verifica que un .tex derivado de una plantilla institucional solo haya
cambiado en sus zonas de contenido.

Las plantillas LaTeX de la Unidad de Investigacion (FACFYM, UNPRG) estan
divididas por comentarios %%%INICIO-X%%% / %%%FIN-X%%%. Unas zonas son de
contenido -se reescriben en cada investigacion- y el resto es forma, que debe
permanecer identica. Este script compara un archivo candidato contra la
plantilla base y falla si algo fuera de las zonas de contenido cambio.

Reconoce las dos plantillas y deduce cual es a partir de la base:

    proyecto  article + pdflatex  perfil o plan de investigacion
    informe   book + xelatex      tesis terminada, por capitulos

Uso:
    python verificar_plantilla_latex.py CANDIDATO.tex --base PLANTILLA.tex
    python verificar_plantilla_latex.py main.tex --base .plantilla-base.tex
    python verificar_plantilla_latex.py tesis.tex --base .plantilla-informe-base.tex
    python verificar_plantilla_latex.py tesis.tex --base base.tex --plantilla informe
    python verificar_plantilla_latex.py main.tex --base base.tex --detalle

Codigos de salida:
    0  la forma se conservo
    1  la forma cambio fuera de las zonas de contenido
    2  error de uso (archivo ausente, marcadores irreconocibles)

Solo biblioteca estandar de Python 3.8+.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List, Tuple

# Zonas cuyo contenido SI se reescribe en cada investigacion. Todo lo demas
# -incluidas las lineas que no estan dentro de ningun marcador- es forma.
#
# Hay dos plantillas institucionales y no comparten marcadores:
#
#   proyecto  article + pdflatex  (perfil o plan de investigacion)
#   informe   book + xelatex      (tesis terminada, por capitulos)
#
# El perfil se detecta a partir de los marcadores presentes en la plantilla
# base, de modo que el usuario no tiene que declararlo.
#
# Los nombres se comparan normalizados (sin tildes, sin enie, en mayusculas),
# porque los marcadores no son homogeneos: unos usan guion tras INICIO y otros
# un espacio, y hay erratas ("GENRAL" en el proyecto, "agardecimientos" en el
# informe).
ZONAS_PROYECTO = {
    "DATOS-TESISTAS",
    "DATOS-TESIS",
    "INFORMACION GENERAL",
    "PLANTEAMIENTO PROBLEMA",
    "DISENO TEORICO",
    "DISENO METODOLOGICO",
    "ASPECTOS ADMINISTRATIVOS",
}

ZONAS_INFORME = {
    "DATOS-TESIS",
    "AGARDECIMIENTOS-DEDICATORIA",
    "RESUMENES",
    "INTRODUCCION",
    "CAPITULO2",
    "CAPITULO3",
    "CAPITULO4",
    "CAPITULO5",
    "CONCLUSIONES",
}

# Marcadores que identifican cada plantilla sin ambiguedad.
HUELLA_PROYECTO = {"PLANTEAMIENTO PROBLEMA", "DISENO METODOLOGICO"}
HUELLA_INFORME = {"CAPITULO2", "CUBIERTA"}

PERFILES = {
    "proyecto": ZONAS_PROYECTO,
    "informe": ZONAS_INFORME,
}

# Erratas conocidas, para que el par INICIO/FIN cierre.
ALIAS = {
    "INFORMACION GENRAL": "INFORMACION GENERAL",
}

MARCADOR = re.compile(r"^\s*%+\s*(INICIO|FIN)[-\s]+(.*?)\s*%*\s*$")


def normalizar(nombre: str) -> str:
    """Quita tildes y enies, colapsa separadores y pasa a mayusculas."""
    sin_tildes = "".join(
        c
        for c in unicodedata.normalize("NFD", nombre)
        if unicodedata.category(c) != "Mn"
    )
    limpio = re.sub(r"[\s_]+", " ", sin_tildes).strip().upper()
    limpio = re.sub(r"\s*-\s*", "-", limpio)
    return ALIAS.get(limpio, limpio)


def leer(ruta: Path) -> List[str]:
    """Lee el archivo normalizando fin de linea; tolera latin-1."""
    for codec in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            texto = ruta.read_text(encoding=codec)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover
        raise SystemExit(f"ERROR: no se pudo decodificar {ruta}")
    return texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def detectar_perfil(lineas: List[str]) -> str:
    """Deduce si la plantilla base es la del proyecto o la del informe."""
    nombres = set()
    for linea in lineas:
        c = MARCADOR.match(linea)
        if c:
            nombres.add(normalizar(c.group(2)))
    if HUELLA_INFORME <= nombres:
        return "informe"
    if HUELLA_PROYECTO & nombres:
        return "proyecto"
    return ""


def particionar(lineas: List[str], zonas: set) -> Tuple[List[str], Dict[str, List[str]]]:
    """Separa las lineas en forma (fuera de zonas de contenido) y contenido.

    Devuelve (lineas_de_forma, {zona: lineas_de_esa_zona}). Las lineas de
    marcador se cuentan como forma: renombrar un marcador es alterar la
    estructura del archivo, no su fondo.
    """
    forma: List[str] = []
    contenido: Dict[str, List[str]] = {}
    zona_abierta: str | None = None

    for numero, linea in enumerate(lineas, 1):
        coincidencia = MARCADOR.match(linea)
        if coincidencia:
            clase, crudo = coincidencia.groups()
            nombre = normalizar(crudo)
            forma.append(f"[marcador] {clase} {nombre}")
            if clase == "INICIO" and nombre in zonas:
                zona_abierta = nombre
                contenido.setdefault(nombre, [])
            elif clase == "FIN" and nombre == zona_abierta:
                zona_abierta = None
            elif clase == "FIN" and nombre in zonas and zona_abierta:
                # La plantilla base tiene una zona sin marcador INICIO
                # (DISENO METODOLOGICO). Su FIN cierra la zona vigente.
                zona_abierta = None
            continue

        if zona_abierta:
            contenido[zona_abierta].append(linea)
        else:
            forma.append(linea)

    if zona_abierta:
        print(
            f"AVISO: la zona {zona_abierta} quedo abierta al final del archivo.",
            file=sys.stderr,
        )
    return forma, contenido


def informar_diferencias(base: List[str], cand: List[str], detalle: bool) -> int:
    """Imprime las diferencias de forma. Devuelve cuantas lineas difieren."""
    diff = list(
        difflib.unified_diff(base, cand, fromfile="plantilla base", tofile="candidato", n=1)
    )
    cambios = [d for d in diff if d.startswith(("+", "-")) and not d.startswith(("+++", "---"))]
    if not cambios:
        return 0

    limite = len(diff) if detalle else min(len(diff), 40)
    for linea in diff[:limite]:
        print("   " + linea.rstrip())
    if limite < len(diff):
        print(f"   ... ({len(diff) - limite} lineas mas; usa --detalle para verlas)")
    return len(cambios)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verifica que solo hayan cambiado las zonas de contenido de la plantilla.",
    )
    parser.add_argument("candidato", type=Path, help="main.tex de la investigacion")
    parser.add_argument(
        "--base",
        type=Path,
        required=True,
        help="main.tex de la plantilla institucional sin modificar",
    )
    parser.add_argument(
        "--plantilla",
        choices=sorted(PERFILES),
        help="fuerza el perfil de plantilla en vez de deducirlo de la base",
    )
    parser.add_argument(
        "--detalle",
        action="store_true",
        help="muestra el diff completo de la forma alterada",
    )
    args = parser.parse_args()

    for ruta in (args.candidato, args.base):
        if not ruta.is_file():
            print(f"ERROR: no se encontro {ruta}", file=sys.stderr)
            return 2

    lineas_base = leer(args.base)
    perfil = args.plantilla or detectar_perfil(lineas_base)
    if not perfil:
        print(
            "ERROR: no se reconocio la plantilla base. Esperaba los marcadores de\n"
            "       la plantilla del proyecto o los de la del informe final.\n"
            "       Puedes forzarla con --plantilla proyecto|informe.",
            file=sys.stderr,
        )
        return 2
    zonas = PERFILES[perfil]

    forma_base, contenido_base = particionar(lineas_base, zonas)
    forma_cand, contenido_cand = particionar(leer(args.candidato), zonas)

    if not contenido_base:
        print(
            "ERROR: no se reconocio ninguna zona de contenido en la plantilla base.\n"
            "       Comprueba que el archivo lleva los marcadores %%%INICIO-X%%%.",
            file=sys.stderr,
        )
        return 2

    print(f"Plantilla      : {perfil}")
    print(f"Plantilla base : {args.base}")
    print(f"Candidato      : {args.candidato}")
    print()

    print("Zonas de contenido reconocidas")
    for zona in sorted(contenido_base):
        lb = len(contenido_base.get(zona, []))
        lc = len(contenido_cand.get(zona, []))
        if zona not in contenido_cand:
            estado = "AUSENTE en el candidato"
        elif contenido_base[zona] == contenido_cand[zona]:
            estado = f"sin cambios ({lb} lineas)"
        else:
            estado = f"reescrita ({lb} -> {lc} lineas)"
        print(f"  - {zona:<26} {estado}")

    faltantes = set(contenido_base) - set(contenido_cand)
    print()

    if forma_base == forma_cand:
        print("OK  La forma se conservo: solo cambiaron zonas de contenido.")
        if faltantes:
            print(
                "AVISO: estas zonas de contenido no aparecen en el candidato: "
                + ", ".join(sorted(faltantes))
            )
        return 0

    print("FALLO  La forma cambio fuera de las zonas de contenido.")
    print()
    n = informar_diferencias(forma_base, forma_cand, args.detalle)
    print()
    print(f"{n} lineas de forma difieren.")
    print(
        "El preambulo, la cubierta, las cabeceras, el bloque de bibliografia y los\n"
        "marcadores son intocables. Restauralos desde la plantilla base y vuelve a\n"
        "escribir solo dentro de las zonas de contenido. Ver la referencia 22 si "
        "trabajas el proyecto, o la 23 si trabajas el informe final."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
