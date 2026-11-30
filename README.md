# Mathematics Research Roadmap 1.2.0

An English-language workspace and assistant for a first thesis in pure or applied mathematics. The student starts with a manageable example, explains a first result from the literature, develops a proof or model, and defends the conclusions they can support.

## Start a project

Use START.cmd on Windows, or run one of these commands from the package root with Python 3.8 or later:

```powershell
.\start.ps1 -Name "My thesis"
```

```sh
sh start.sh 'My thesis'
```

Open the generated project in your assistant and follow its AGENTS.md or CLAUDE.md instructions. The project includes local skill copies, a research status record, traceability tables and neutral English LaTeX templates. For manual use, follow [the protocol](PROTOCOLO.md). See [installation and portability](INSTALAR.md) for other commands.

![Graphical abstract showing traceability and student support](Graphical-Abstract-1.2.png)

## How it works

The [18 phases](ruta-investigacion-matematica/SKILL.md) include eight repeatable reviews. After reading the PDFs, the student revisits the question and assumptions using specific passages. Each approved change is linked to the objectives and claims it affects. The [undergraduate coaching guide](ruta-investigacion-matematica/references/34-acompanamiento-licenciatura.md) provides examples involving projections and Euler's method.

[Lean](ruta-investigacion-matematica/references/33-verificacion-formal.md) is optional. The bundled example shows how to check an exact statement and inspect its proof dependencies. The [edition notes](REVISION.md) explain the adaptation.
