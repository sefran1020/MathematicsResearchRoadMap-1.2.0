# Start and move a project

Install Python 3.8 or later. For PDF output install a LaTeX distribution with pdfLaTeX, BibTeX and latexmk. Lean is optional.

On Windows run START.cmd, or use start.ps1 with -Name and optionally -Destination. On Linux or macOS run sh start.sh "My thesis" and optionally append --destination /path/to/projects. You can also run python crear_proyecto.py "My thesis". The default parent directory is proyectos/. A project with the same name is protected against replacement.

Open the generated directory in your assistant. Each workspace has .agents and .claude skill copies. Include both hidden directories when moving a project. The inherited installer and diagnostic commands are instalar.py and diagnostico.py. Run instalar.py --help for options. Some maintenance commands, filenames and CSV column names retain their Spanish identifiers for compatibility.

Compile the proposal inside proyecto/ with latexmk -pdf main.tex. Compile the report inside informe/ with latexmk -pdf plantillaTesisFinal.tex. Open each PDF and review the mathematics, cross-references and bibliography.
