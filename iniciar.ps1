[CmdletBinding()]
param([Alias('Name')][string]$Nombre, [Alias('Destination')][string]$Destino)
$ErrorActionPreference = 'Stop'
$argumentos = @((Join-Path $PSScriptRoot 'crear_proyecto.py'))
if ($Nombre) { $argumentos += $Nombre }
if ($Destino) { $argumentos += @('--destino', $Destino) }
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
Write-Error 'Python 3.8 or later must be installed.'
exit 1
