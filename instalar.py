#!/usr/bin/env python3
"""Instala la skill matematica en Claude Code, Codex y Antigravity."""
import argparse
from datetime import datetime
import hashlib
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import uuid

sys.dont_write_bytecode = True
NOMBRE = "ruta-investigacion-matematica"
PERSONALES = {
    "claude": Path(".claude/skills"),
    "codex": Path(".agents/skills"),
    "antigravity": Path(".gemini/config/skills"),
}
LOCALES = {
    "claude": Path(".claude/skills"),
    "codex": Path(".agents/skills"),
    "antigravity": Path(".agents/skills"),
}


def sin_enlaces(ruta):
    """No escribir a traves de symlinks/junctions inesperados."""
    ruta = Path(os.path.abspath(str(ruta)))
    for parte in (ruta, *ruta.parents):
        attrs = getattr(parte.lstat(), "st_file_attributes", 0) if parte.exists() or parte.is_symlink() else 0
        if parte.is_symlink() or attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
            raise ValueError("Ruta enlazada; elija una carpeta directa: " + str(parte))
    return ruta


def inventario(carpeta):
    carpeta = sin_enlaces(carpeta)
    datos = {}
    for ruta in sorted(carpeta.rglob("*")):
        relativo = ruta.relative_to(carpeta)
        if "__pycache__" in relativo.parts or ruta.suffix == ".pyc":
            continue
        sin_enlaces(ruta)
        if ruta.is_file():
            datos[relativo.as_posix()] = hashlib.sha256(ruta.read_bytes()).hexdigest()
    return datos


def destinos(raiz, target="todos", personal=False):
    tabla = PERSONALES if personal else LOCALES
    agentes = list(tabla) if target == "todos" else [target]
    return list(dict.fromkeys(raiz / tabla[agente] / NOMBRE for agente in agentes))


def instalar(origen, raiz, target="todos", personal=False, dry_run=False, replace=False):
    origen = sin_enlaces(origen)
    raiz = sin_enlaces(raiz)
    if not (origen / "SKILL.md").is_file():
        raise ValueError("Paquete incompleto: falta SKILL.md.")
    if not raiz.is_dir():
        raise ValueError("La carpeta de usuario/proyecto debe existir: " + str(raiz))
    esperado = inventario(origen)
    plan = []
    # Resolver todos los conflictos antes de escribir el primer destino.
    for destino in destinos(raiz, target, personal):
        sin_enlaces(destino)
        if destino == origen or origen in destino.parents or destino in origen.parents:
            raise ValueError("Origen y destino no pueden contenerse entre si.")
        if destino.exists():
            if not destino.is_dir():
                raise ValueError("El destino es un archivo: " + str(destino))
            if inventario(destino) == esperado:
                plan.append((destino, "sin cambios"))
                continue
            if not replace:
                raise ValueError("Ya existe una version distinta: " + str(destino)
                                 + ". Use --replace para respaldarla antes de actualizar.")
            plan.append((destino, "actualizar con respaldo"))
        else:
            plan.append((destino, "instalar"))
    for destino, accion in plan:
        print(("SIMULACION: " if dry_run else "") + accion + ": " + str(destino))
    if dry_run:
        return plan
    for destino, accion in plan:
        if accion == "sin cambios":
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        # TemporaryDirectory limpia solo su propio staging, nunca un destino del usuario.
        with tempfile.TemporaryDirectory(prefix=".ruta-matematica-", dir=str(destino.parent)) as temporal:
            staged = Path(temporal) / NOMBRE
            shutil.copytree(origen, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            if inventario(staged) != esperado:
                raise OSError("Copia incompleta en staging; no se reemplazo el destino.")
            respaldo = None
            if accion == "actualizar con respaldo":
                sello = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
                respaldo = sin_enlaces(raiz / ".ruta-matematica-respaldos" / sello / NOMBRE)
                respaldo.parent.mkdir(parents=True, exist_ok=False)
                destino.rename(respaldo)
                print("Respaldo conservado: " + str(respaldo))
            elif destino.exists():
                raise OSError("El destino aparecio durante la copia; no se sobrescribe.")
            try:
                staged.rename(destino)
            except OSError:
                if respaldo is not None and not destino.exists():
                    respaldo.rename(destino)
                raise
            if inventario(destino) != esperado:
                raise OSError("Verificacion final fallida: " + str(destino))
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--project", type=Path, help="Proyecto existente; no cambia tesis ni instrucciones")
    scope.add_argument("--user-root", type=Path, help="Carpeta personal alternativa existente (pruebas/portabilidad)")
    parser.add_argument("--target", choices=["todos", *PERSONALES], default="todos")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar destinos sin escribir")
    parser.add_argument("--replace", action="store_true", help="Actualizar conservando respaldo fuera de skills")
    args = parser.parse_args()
    if sys.version_info < (3, 8):
        parser.error("Se requiere Python 3.8 o posterior.")
    raiz = args.project if args.project is not None else (args.user_root or Path.home())
    instalar(Path(__file__).resolve().parent / NOMBRE, raiz, args.target,
             personal=args.project is None, dry_run=args.dry_run, replace=args.replace)
    print("Simulacion terminada." if args.dry_run else
          "Instalacion verificada. Abra una conversacion nueva y solicite ruta-investigacion-matematica.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print("No se completo la instalacion: " + str(exc), file=sys.stderr)
        print("Las copias ya verificadas y los respaldos se conservan. Corrija la causa y vuelva a ejecutar.", file=sys.stderr)
        sys.exit(1)
