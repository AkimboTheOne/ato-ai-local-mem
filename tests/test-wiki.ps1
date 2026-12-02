$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$temp = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$install = Join-Path $temp 'installed-skill'
$pythonCommand = Get-Command python3 -ErrorAction SilentlyContinue
if (-not $pythonCommand) { $pythonCommand = Get-Command python -ErrorAction Stop }

function Assert-True([bool]$Condition, [string]$Message) { if (-not $Condition) { throw $Message } }
function Assert-Fails([scriptblock]$Action, [string]$Message) {
    try { & $Action; throw "se esperaba fallo: $Message" } catch {
        if ($_.Exception.Message -like "se esperaba fallo:*") { throw }
    }
}

try {
    New-Item -ItemType Directory -Path $install -Force | Out-Null
    foreach ($name in @('SKILL.md','VERSION','WIKI_FORMAT')) { Copy-Item -LiteralPath (Join-Path $root $name) -Destination $install }
    foreach ($name in @('scripts','templates')) { Copy-Item -LiteralPath (Join-Path $root $name) -Destination $install -Recurse }

    Copy-Item -LiteralPath (Join-Path $root 'wiki-model') -Destination (Join-Path $install 'wiki') -Recurse

    $rootCheck = & (Join-Path $root 'scripts/wiki.ps1') check
    $installCheck = & (Join-Path $install 'scripts/wiki.ps1') check
    Assert-True ($rootCheck -contains 'wiki.state: valid') 'el diagnóstico del skill actual no confirmó su wiki'
    Assert-True ($installCheck -contains 'wiki.state: valid') 'el diagnóstico de la copia instalada no confirmó su wiki'
    Assert-Fails { & (Join-Path $install 'scripts/wiki.ps1') check -Target $temp } 'selector -Target'
    Assert-Fails { & (Join-Path $install 'scripts/wiki.ps1') check -Source } 'selector -Source'

    $catalogPath = Join-Path $install 'wiki/_indexes/catalog.json'
    $catalogOriginal = [System.IO.File]::ReadAllText($catalogPath)
    [System.IO.File]::WriteAllText($catalogPath, '{"schema_version":1,"documents":{},"domains":{}}')
    Assert-Fails { & (Join-Path $install 'scripts/wiki.ps1') check } 'tipos de catálogo incompatibles'
    [System.IO.File]::WriteAllText($catalogPath, $catalogOriginal)

    $domainTemplatePath = Join-Path $install 'templates/wiki-layout/domain-AGENTS.md'
    $domainTemplate = [System.IO.File]::ReadAllText($domainTemplatePath)
    foreach ($lineEnding in @("`n", "`r`n")) {
        $normalized = $domainTemplate -replace "`r?`n", $lineEnding
        [System.IO.File]::WriteAllText($domainTemplatePath, $normalized)
        $suffix = if ($lineEnding -eq "`n") { 'lf' } else { 'crlf' }
        & (Join-Path $install 'scripts/wiki.ps1') create-domain -Id "sample-$suffix" -Title "Domain $suffix"
        $created = [System.IO.File]::ReadAllText((Join-Path $install "wiki/20_domains/sample-$suffix/AGENTS.md"))
        Assert-True ($created.Contains("# Dominio: Domain $suffix")) "creación con plantilla $suffix"
        Assert-True ($created.Contains($lineEnding)) "saltos de línea $suffix"
    }

    $domainOutput = (& (Join-Path $install 'scripts/wiki.ps1') create-domain -Id isolated -Title 'Isolated Skill' 3>&1 | Out-String)
    Assert-True ($domainOutput.Contains('content.py reindex')) 'create-domain no avisó que debía reconstruirse el catálogo'
    Assert-True (Test-Path -LiteralPath (Join-Path $install 'wiki/20_domains/isolated/domain.yml')) 'el dominio no se creó en la raíz instalada'
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $root 'wiki/20_domains/isolated'))) 'se modificó la wiki del repositorio anfitrión'
    & (Join-Path $install 'scripts/wiki.ps1') check

    $samplePath = Join-Path $install 'wiki/10_areas/sample.md'
    [System.IO.File]::WriteAllText($samplePath, "---`nid: sample`ntype: lesson`nstatus: active`ncreated: 2026-12-01`nupdated: 2026-12-01`nsummary: reindex-warning-sentinel`nsources: []`n---`n# Sample`n")
    Remove-Item -LiteralPath $catalogPath
    $initOutput = (& (Join-Path $install 'scripts/wiki.ps1') init-layout 3>&1 | Out-String)
    Assert-True ($initOutput.Contains('content.py reindex')) 'la inicialización no avisó que el catálogo debía reconstruirse'
    & $pythonCommand.Source (Join-Path $install 'scripts/content.py') reindex | Out-Null
    $searchOutput = (& $pythonCommand.Source (Join-Path $install 'scripts/search.py') sample | Out-String)
    Assert-True ($searchOutput.Contains('10_areas/sample.md')) "reindex no publicó el documento en el catálogo: $searchOutput"
    & (Join-Path $install 'scripts/wiki.ps1') init-layout
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $install 'wiki/99_runtime'))) 'el layout creó una reserva RAG'

    $recordsPath = Join-Path $install 'wiki/records'
    New-Item -ItemType Directory -Path $recordsPath -Force | Out-Null
    [System.IO.File]::WriteAllText((Join-Path $recordsPath 'legacy.md'), "---`nid: legacy`ntype: resource`nstatus: active`ncreated: 2026-12-01`nupdated: 2026-12-01`nsummary: legacy-record-search-sentinel`nauthor: human`nsources: []`n---`n# Legacy`n")
    $migrationOutput = (& (Join-Path $install 'scripts/wiki.ps1') migration-plan 3>&1 | Out-String)
    Assert-True ($migrationOutput.Contains('content.py reindex')) 'migration-plan no avisó que debía reconstruirse el catálogo'
    $proposal = Get-Content -LiteralPath (Join-Path $install 'wiki/00_inbox/decisions-pending/legacy.md') -Raw
    Assert-True ($proposal.Contains('summary:')) 'migration-plan creó una propuesta sin resumen'
    & $pythonCommand.Source (Join-Path $install 'scripts/content.py') reindex | Out-Null
    $proposalSearch = (& $pythonCommand.Source (Join-Path $install 'scripts/search.py') 'propuesta pendiente de revisión' | Out-String)
    Assert-True ($proposalSearch.Contains('00_inbox/decisions-pending/legacy.md')) 'la propuesta no quedó indexada'
    $applyOutput = (& (Join-Path $install 'scripts/wiki.ps1') migration-apply -Domain isolated -Record legacy.md 3>&1 | Out-String)
    Assert-True ($applyOutput.Contains('content.py reindex')) 'migration-apply no avisó que debía reconstruirse el catálogo'
    & $pythonCommand.Source (Join-Path $install 'scripts/content.py') reindex | Out-Null
    $movedSearch = (& $pythonCommand.Source (Join-Path $install 'scripts/search.py') legacy-record-search-sentinel | Out-String)
    Assert-True ($movedSearch.Contains('20_domains/isolated/records/legacy.md')) 'el registro movido no quedó indexado'

    foreach ($lineBreak in @("`r", "`n")) {
        $domainId = if ($lineBreak -eq "`r") { 'invalid-cr' } else { 'invalid-lf' }
        Assert-Fails { & (Join-Path $install 'scripts/wiki.ps1') create-domain -Id $domainId -Title "Invalid${lineBreak}Title" } "título con $domainId"
        Assert-True (-not (Test-Path -LiteralPath (Join-Path $install "wiki/20_domains/$domainId"))) "se creó el dominio $domainId"
        Remove-Item -LiteralPath (Join-Path $install 'wiki/.local-mem.lock') -Force -ErrorAction SilentlyContinue
    }

    $outsideDomains = Join-Path $temp 'outside-domains'
    New-Item -ItemType Directory -Path $outsideDomains | Out-Null
    $domainsPath = Join-Path $install 'wiki/20_domains'
    $domainsBackup = Join-Path $install 'wiki/20_domains.local'
    Move-Item -LiteralPath $domainsPath -Destination $domainsBackup
    $linkType = if ($IsWindows) { 'Junction' } else { 'SymbolicLink' }
    New-Item -ItemType $linkType -Path $domainsPath -Target $outsideDomains | Out-Null
    Assert-Fails { & (Join-Path $install 'scripts/wiki.ps1') check } 'punto de reparse dentro de la wiki'
    Assert-Fails { & (Join-Path $install 'scripts/wiki.ps1') create-domain -Id escaped } 'escritura a través del punto de reparse'
    Assert-True (-not (Test-Path -LiteralPath (Join-Path $outsideDomains 'escaped'))) 'se escribió fuera de la wiki'
    Remove-Item -LiteralPath $domainsPath -Force
    Move-Item -LiteralPath $domainsBackup -Destination $domainsPath
    & (Join-Path $install 'scripts/wiki.ps1') check

    $formatPath = Join-Path $install 'WIKI_FORMAT'
    [System.IO.File]::WriteAllText($formatPath, '99')
    Assert-Fails { & (Join-Path $install 'scripts/wiki.ps1') check } 'formato incompatible'
    [System.IO.File]::WriteAllText($formatPath, '4')
    & (Join-Path $install 'scripts/wiki.ps1') check
    Write-Output 'pruebas de wiki raíz única superadas'
}
finally {
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
