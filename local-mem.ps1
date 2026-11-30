$ErrorActionPreference = 'Stop'

$scriptRoot = $PSScriptRoot
$versionCheck = 'import sys; print(int(sys.version_info >= (3, 11)))'
$pythonCommand = $null
$pythonPrefix = @()

foreach ($candidate in @(
    @{ Name = 'py'; Prefix = @('-3') },
    @{ Name = 'python'; Prefix = @() }
)) {
    $command = Get-Command $candidate.Name -ErrorAction SilentlyContinue
    if ($null -eq $command) { continue }
    $candidatePath = $command.Source
    $prefix = $candidate.Prefix
    $version = & $candidatePath @prefix -c $versionCheck 2>$null
    if ($LASTEXITCODE -eq 0 -and $version -eq '1') {
        $pythonCommand = $candidatePath
        $pythonPrefix = $prefix
        break
    }
}

if ($null -eq $pythonCommand) {
    Write-Error 'Se requiere Python 3.11 o posterior (py -3 o python).'
    exit 2
}

Write-Host 'local-mem — asistente de instalación'
Write-Host ''
Write-Host '1) Instalar'
Write-Host '2) Actualizar'
Write-Host 'q) Salir'
while ($true) {
    $choice = Read-Host 'Elige una opción'
    switch ($choice) {
        '1' { $operation = 'install'; break }
        '2' { $operation = 'update'; break }
        { $_ -in @('q', 'Q') } { exit 0 }
        default { Write-Host 'Opción no válida; elige 1, 2 o q.' }
    }
    if ($operation) { break }
}

$project = Read-Host 'Ruta del proyecto anfitrión'
if ([string]::IsNullOrWhiteSpace($project)) {
    Write-Error 'Indica la ruta del proyecto anfitrión.'
    exit 2
}

$skillsDir = Read-Host 'Directorio padre de skills [predeterminado: .agents/skills]'
if (-not [string]::IsNullOrWhiteSpace($skillsDir) -and -not [System.IO.Path]::IsPathRooted($skillsDir)) {
    $skillsDir = Join-Path $project $skillsDir
}
$arguments = @()
$arguments += $pythonPrefix
$arguments += (Join-Path (Join-Path $scriptRoot 'scripts') "$operation.py")
$arguments += $project
$arguments += '--apply'
if (-not [string]::IsNullOrWhiteSpace($skillsDir)) {
    $arguments += @('--skills-dir', $skillsDir)
}

& $pythonCommand @arguments
exit $LASTEXITCODE
