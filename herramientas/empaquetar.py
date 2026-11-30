#!/usr/bin/env python3
"""Construye el ZIP portable usando una lista explicita de recursos distribuibles."""
import hashlib
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
PAQUETE = Path(__file__).resolve().parents[1]
CARPETAS = ["ruta-investigacion-matematica", "plantilla", "plantilla-informe", "herramientas"]
ARCHIVOS = ["README.md", "PROTOCOLO.md", "INSTALAR.md", "REVISION.md", "VERSION", "BIBLIOGRAFIA-MATEMATICA.bib",
            "crear_proyecto.py", "instalar.py", "diagnostico.py", "INICIAR.cmd", "iniciar.ps1", "iniciar.sh",
            "INSTALAR.cmd", "instalar.ps1", "instalar.sh", "START.cmd", "start.ps1", "start.sh", "Graphical-Abstract-1.2.png"]


def main():
    version = (PAQUETE / "VERSION").read_text(encoding="utf-8").strip()
    archivos = [PAQUETE / nombre for nombre in ARCHIVOS]
    for nombre in CARPETAS:
        carpeta = PAQUETE / nombre
        if not carpeta.is_dir():
            raise ValueError("Falta carpeta: " + nombre)
        for archivo in carpeta.rglob("*"):
            if "__pycache__" in archivo.parts or archivo.suffix in {".pyc", ".aux", ".log", ".bcf", ".blg", ".bbl", ".pdf"}:
                continue
            if archivo.is_symlink():
                raise ValueError("No se distribuyen enlaces: " + str(archivo))
            if archivo.is_file():
                archivos.append(archivo)
    contenido = {}
    for archivo in sorted(archivos):
        if not archivo.is_file() or archivo.is_symlink():
            raise ValueError("Recurso ausente o enlazado: " + str(archivo))
        contenido[archivo.relative_to(PAQUETE).as_posix()] = archivo.read_bytes()
    manifiesto = "".join(hashlib.sha256(datos).hexdigest() + "  " + nombre + "\n"
                        for nombre, datos in sorted(contenido.items()))
    contenido["MANIFIESTO.sha256"] = manifiesto.encode("utf-8")
    salida = PAQUETE / "Distribucion"
    salida.mkdir(exist_ok=True)
    destino = salida / ("Mathematics-Research-Roadmap-" + version + ".zip")
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nombre, datos in sorted(contenido.items()):
            info = zipfile.ZipInfo("Mathematics-Research-Roadmap/" + nombre, date_time=(2026, 9, 10, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if nombre.endswith(".sh") else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, datos)
    with zipfile.ZipFile(destino) as z:
        if z.testzip() is not None:
            raise ValueError("Fallo de integridad ZIP.")
        for nombre, datos in contenido.items():
            if z.read("Mathematics-Research-Roadmap/" + nombre) != datos:
                raise ValueError("Diferencia en ZIP: " + nombre)
    digest = hashlib.sha256(destino.read_bytes()).hexdigest()
    (salida / (destino.name + ".sha256")).write_text(digest + "  " + destino.name + "\n", encoding="utf-8")
    print(str(destino))
    print(str(len(contenido)) + " archivos; " + str(destino.stat().st_size) + " bytes; SHA256 " + digest)


if __name__ == "__main__":
    main()
