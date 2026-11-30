#!/usr/bin/env python3
"""Comprueba el ZIP generado y crea un proyecto aislado desde su copia extraida."""
import hashlib
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
PAQUETE = Path(__file__).resolve().parents[1]


def main():
    version = (PAQUETE / "VERSION").read_text(encoding="utf-8").strip()
    archivo = PAQUETE / "Distribucion" / ("Mathematics-Research-Roadmap-" + version + ".zip")
    esperado = archivo.with_name(archivo.name + ".sha256").read_text(encoding="utf-8").split()[0]
    assert hashlib.sha256(archivo.read_bytes()).hexdigest() == esperado, "SHA256 del ZIP no coincide"
    with tempfile.TemporaryDirectory(prefix="ruta-matematica-zip-") as temporal:
        raiz = Path(temporal).resolve()
        with zipfile.ZipFile(archivo) as z:
            assert z.testzip() is None, "ZIP danado"
            for nombre in z.namelist():
                partes = PurePosixPath(nombre).parts
                assert partes and partes[0] == "Mathematics-Research-Roadmap" and ".." not in partes, "Ruta ZIP invalida"
                assert "Distribucion" not in partes and "proyectos" not in partes and "__pycache__" not in partes
            z.extractall(raiz)
        copia = raiz / "Mathematics-Research-Roadmap"
        for comando in [
            [sys.executable, "-B", str(copia / "diagnostico.py")],
            [sys.executable, "-B", str(copia / "instalar.py"), "--user-root", str(raiz), "--dry-run"],
            [sys.executable, "-B", str(copia / "crear_proyecto.py"), "Tesis portable", "--destino", str(raiz)],
        ]:
            resultado = subprocess.run(comando, cwd=raiz, capture_output=True, text=True, errors="replace")
            if resultado.returncode:
                raise RuntimeError(resultado.stdout + resultado.stderr)
        proyecto = raiz / "Tesis portable"
        source = copia / "ruta-investigacion-matematica"
        for archivoFuente in source.rglob("*"):
            if archivoFuente.is_file():
                for destino in [".agents", ".claude"]:
                    copiaFuente = proyecto / destino / "skills/ruta-investigacion-matematica" / archivoFuente.relative_to(source)
                    assert copiaFuente.read_bytes() == archivoFuente.read_bytes(), str(copiaFuente)
        for documento, base in [("proyecto/main.tex", "plantilla/main.tex"),
                                ("informe/plantillaTesisFinal.tex", "plantilla-informe/plantillaTesisFinal.tex")]:
            assert (proyecto / documento).read_bytes() == (copia / base).read_bytes()
        assert (proyecto / "BIBLIOGRAFIA-MATEMATICA.bib").read_bytes() == (copia / "BIBLIOGRAFIA-MATEMATICA.bib").read_bytes()
        estado = (proyecto / "ESTADO.md").read_text(encoding="utf-8")
        assert "Purpose (noun phrase):" in estado and "## Coherence reviews" in estado
        for nombre, primera_columna in [("matriz-trazabilidad.csv", "objetivo_id"),
                                       ("registro-afirmaciones.csv", "afirmacion_id")]:
            filas = (proyecto / nombre).read_text(encoding="utf-8").splitlines()
            assert len(filas) == 1 and filas[0].split(",")[0] == primera_columna, nombre
        print("OK: SHA256, ZIP, manifiesto, diagnostico, instalador y proyecto desde paquete extraido.")


if __name__ == "__main__":
    main()
