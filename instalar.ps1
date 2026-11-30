[CmdletBinding()]
param(
    [ValidateSet('todos','claude','codex','antigravity')][string]$Target = 'todos',
    [string]$Project,
    [string]$UserRoot,
    [switch]$DryRun,
    [switch]$Replace
)
$ErrorActionPreference = 'Stop'
$argumentos = @((Join-Path $PSScriptRoot 'instalar.py'), '--target', $Target)
if ($Project) { $argumentos += @('--project', $Project) }
if ($UserRoot) { $argumentos += @('--user-root', $UserRoot) }
if ($DryRun) { $argumentos += '--dry-run' }
if ($Replace) { $argumentos += '--replace' }
$interpretes = @(@{Nombre='py'; Prefijo=@('-3')}, @{Nombre='python'; Prefijo=@()}, @{Nombre='python3'; Prefijo=@()})
foreach ($interprete in $interpretes) {
    if (Get-Command $interprete.Nombre -ErrorAction SilentlyContinue) {
        $prefijo = $interprete.Prefijo
        try {
            $ErrorActionPreference = 'Continue'
            & $interprete.Nombre @prefijo -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)' 2>$null
            $versionValida = $LASTEXITCODE -eq 0
        } finally { $ErrorActionPreference = 'Stop' }
        if ($versionValida) { & $interprete.Nombre @prefijo @argumentos; exit $LASTEXITCODE }
    }
}
Write-Error 'Instale Python 3.8 o posterior desde python.org y vuelva a ejecutar. No se modifico la instalacion.'
exit 1
