#!/usr/bin/env python3
"""Pruebas aisladas del instalador; nunca utiliza la carpeta personal real."""
import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
PAQUETE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PAQUETE))
from instalar import instalar, inventario, NOMBRE


class Instalacion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ruta-matematica-prueba-")
        self.root = Path(self.tmp.name).resolve()
        self.source = PAQUETE / NOMBRE

    def tearDown(self):
        self.tmp.cleanup()

    def install(self, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return instalar(self.source, self.root, **kwargs)

    def test_personal_tres_destinos_y_repeticion(self):
        plan = self.install(personal=True)
        self.assertEqual(len(plan), 3)
        esperado = inventario(self.source)
        for destino, _ in plan:
            self.assertEqual(inventario(destino), esperado)
        antes = inventario(self.root)
        self.assertTrue(all(accion == "sin cambios" for _, accion in self.install(personal=True)))
        self.assertEqual(inventario(self.root), antes)

    def test_local_dos_copias_sin_alterar_documentos(self):
        (self.root / "AGENTS.md").write_text("instrucciones propias", encoding="utf-8")
        (self.root / "tesis.tex").write_text("tesis existente", encoding="utf-8")
        plan = self.install()
        self.assertEqual(len(plan), 2)
        self.assertEqual((self.root / "AGENTS.md").read_text(encoding="utf-8"), "instrucciones propias")
        self.assertEqual((self.root / "tesis.tex").read_text(encoding="utf-8"), "tesis existente")

    def test_target_individual(self):
        for agente in ["claude", "codex", "antigravity"]:
            with self.subTest(agente=agente):
                raiz = self.root / agente
                raiz.mkdir()
                with contextlib.redirect_stdout(io.StringIO()):
                    plan = instalar(self.source, raiz, target=agente, personal=True)
                self.assertEqual(len(plan), 1)
                self.assertEqual(inventario(plan[0][0]), inventario(self.source))

    def test_simulacion_no_escribe(self):
        self.install(personal=True, dry_run=True)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_conflicto_detectado_antes_de_copiar(self):
        destino = self.root / ".agents/skills" / NOMBRE
        destino.mkdir(parents=True)
        (destino / "nota.txt").write_text("propio")
        antes = inventario(self.root)
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(inventario(self.root), antes)
        self.assertFalse((self.root / ".claude").exists())

    def test_actualizar_respalda_y_no_toca_otras_skills(self):
        self.install(target="codex")
        destino = self.root / ".agents/skills" / NOMBRE
        (destino / "personal.txt").write_text("adaptacion personal")
        otra = self.root / ".agents/skills/otra/SKILL.md"
        otra.parent.mkdir()
        otra.write_text("otra skill")
        anterior = inventario(destino)
        self.install(target="codex", replace=True)
        respaldos = list((self.root / ".ruta-matematica-respaldos").glob("*/" + NOMBRE))
        self.assertEqual(len(respaldos), 1)
        self.assertEqual(inventario(respaldos[0]), anterior)
        self.assertEqual(inventario(destino), inventario(self.source))
        self.assertEqual(otra.read_text(), "otra skill")

    def test_destino_enlace_rechazado(self):
        externo = self.root / "externo"
        externo.mkdir()
        enlace = self.root / ".agents"
        try:
            enlace.symlink_to(externo, target_is_directory=True)
        except OSError:
            self.skipTest("El sistema no permite crear symlinks en esta sesion")
        with self.assertRaises(ValueError):
            self.install(target="codex")
        self.assertEqual(list(externo.iterdir()), [])

    def test_paquete_trasladado_crea_proyecto_completo(self):
        copia = self.root / "Paquete con espacios y áñ"
        shutil.copytree(PAQUETE, copia, ignore=shutil.ignore_patterns("Distribucion", "proyectos", "__pycache__"))
        padre = self.root / "Investigaciones nuevas"
        proc = subprocess.run([sys.executable, str(copia / "crear_proyecto.py"), "Mi tesis", "--destino", str(padre)],
                              cwd=self.root, capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        proyecto = padre / "Mi tesis"
        for ruta in [".claude/skills/" + NOMBRE, ".agents/skills/" + NOMBRE]:
            self.assertEqual(inventario(proyecto / ruta), inventario(self.source))
        for archivo in ["AGENTS.md", "CLAUDE.md", "proyecto/main.tex", "informe/plantillaTesisFinal.tex",
                        "proyecto/.plantilla-base.tex", "informe/.plantilla-base.tex", "BIBLIOGRAFIA-MATEMATICA.bib"]:
            self.assertTrue((proyecto / archivo).is_file(), archivo)
        antes = inventario(proyecto)
        otra = subprocess.run(proc.args, cwd=self.root, capture_output=True)
        self.assertNotEqual(otra.returncode, 0)
        self.assertEqual(inventario(proyecto), antes)

    def test_cli_nombre_invalido_no_crea_carpeta(self):
        for nombre in ["../escape", "CON", "ruta/otra", "termina."]:
            proc = subprocess.run([sys.executable, str(PAQUETE / "crear_proyecto.py"), nombre,
                                   "--destino", str(self.root)], capture_output=True)
            self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_lanzadores_powershell(self):
        shell = shutil.which("powershell.exe") or shutil.which("pwsh")
        if not shell:
            self.skipTest("PowerShell no disponible")
        personal = self.root / "Usuario con espacios"
        personal.mkdir()
        proc = subprocess.run([shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                               str(PAQUETE / "instalar.ps1"), "-UserRoot", str(personal)],
                              capture_output=True, text=True, errors="replace")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(inventario(personal / ".gemini/config/skills" / NOMBRE), inventario(self.source))
        proc = subprocess.run([shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                               str(PAQUETE / "iniciar.ps1"), "-Nombre", "Tesis PowerShell", "-Destino", str(self.root)],
                              capture_output=True, text=True, errors="replace")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue((self.root / "Tesis PowerShell/.claude/skills" / NOMBRE / "SKILL.md").is_file())

    def test_lanzadores_sh(self):
        shell = shutil.which("sh")
        if not shell:
            self.skipTest("Shell POSIX no disponible")
        personal = self.root / "Usuario shell"
        personal.mkdir()
        proc = subprocess.run([shell, (PAQUETE / "instalar.sh").as_posix(), "--user-root", personal.as_posix()],
                              capture_output=True, text=True, errors="replace")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(inventario(personal / ".agents/skills" / NOMBRE), inventario(self.source))
        proc = subprocess.run([shell, (PAQUETE / "iniciar.sh").as_posix(), "Tesis Shell", "--destino", self.root.as_posix()],
                              capture_output=True, text=True, errors="replace")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue((self.root / "Tesis Shell/.claude/skills" / NOMBRE / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
