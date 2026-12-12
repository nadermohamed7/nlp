$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$modelName = 'kareem-hf-provisional:latest'
$runtime = Get-Content -LiteralPath 'backend/data/model_runtime.json' -Raw | ConvertFrom-Json
$release = Get-Content -LiteralPath 'backend/data/active_release.json' -Raw | ConvertFrom-Json
if (-not $runtime.enabled -or $runtime.chat_model -ne $modelName -or $runtime.chat_generation -ne 'provisional' -or $release.active_release -ne 'expanded_v1') {
    throw 'The checked-in HF provisional runtime or expanded release configuration has changed.'
}
$models = Invoke-RestMethod 'http://127.0.0.1:11434/api/tags'
if ($modelName -notin $models.models.name -or 'bge-m3:latest' -notin $models.models.name) {
    throw 'Ollama must have kareem-hf-provisional:latest and bge-m3:latest installed locally.'
}
$pythonPath = Join-Path $projectRoot 'backend/.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Create backend/.venv and install backend/requirements.txt as described in README.md.'
}
$env:PYTHONUTF8 = '1'
$env:TEMP = $projectRoot
$env:TMP = $projectRoot
$env:RAG_RELEASE_MANIFEST = Join-Path $projectRoot 'backend/data/active_release.json'
$env:RAG_MODEL_CONFIG = Join-Path $projectRoot 'backend/data/model_runtime.json'
$env:RAG_KB_PATH = Join-Path $projectRoot $release.kb_path
$env:RAG_INDEX_PATH = Join-Path $projectRoot $release.index_path
$env:RAG_PROVIDER = 'ollama'
$env:RAG_CHAT_MODEL = $modelName
$env:RAG_CHAT_GENERATION = 'provisional'
$env:RAG_EMBEDDING_MODEL = 'bge-m3'
$env:RAG_SERVICE_ENABLED = 'true'
$env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434'
New-Item -ItemType Directory -Path 'logs' -Force | Out-Null
$ownedBackend = $null
try {
    $backendListener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
    if ($backendListener) {
        $health = Invoke-RestMethod 'http://127.0.0.1:8000/api/health'
        if ($health.chat_model -ne $modelName -or $health.chat_generation -ne 'provisional' -or $health.policy_count -ne 60 -or $health.fact_count -ne 132) {
            throw 'Port 8000 belongs to a different runtime. Stop that server before starting this project.'
        }
    } else {
        $ownedBackend = Start-Process -FilePath $pythonPath -ArgumentList '-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $projectRoot 'logs/backend.out.log') -RedirectStandardError (Join-Path $projectRoot 'logs/backend.err.log')
        $ready = $false
        for ($attempt = 0; $attempt -lt 60; $attempt++) {
            if ($ownedBackend.HasExited) { throw 'Backend failed to start; see logs/backend.err.log.' }
            try {
                $health = Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2
                if ($health.chat_model -eq $modelName -and $health.chat_generation -eq 'provisional' -and $health.policy_count -eq 60 -and $health.fact_count -eq 132) { $ready = $true; break }
            } catch { }
            Start-Sleep -Milliseconds 500
        }
        if (-not $ready) { throw 'Backend startup timed out; see logs/backend.err.log.' }
    }
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
    $frontendListener = Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue
    if ($frontendListener) {
        $frontendHealth = Invoke-RestMethod 'http://localhost:3000/api/health'
        $page = (Invoke-WebRequest 'http://localhost:3000/' -UseBasicParsing).Content.Trim()
        $builtPage = (Get-Content -LiteralPath 'dist/index.html' -Raw -Encoding UTF8).Trim()
        $servedAsset = [regex]::Match($page, 'src="(/assets/[^\"]+\.js)"').Groups[1].Value
        $builtAsset = [regex]::Match($builtPage, 'src="(/assets/[^\"]+\.js)"').Groups[1].Value
        if ($frontendHealth.chat_model -ne $modelName -or -not $servedAsset -or $servedAsset -ne $builtAsset) {
            throw 'Port 3000 belongs to another frontend. Stop it before starting this project.'
        }
    } else {
        $nodePath = (Get-Command node -ErrorAction Stop).Source
        $vitePath = Join-Path $projectRoot 'node_modules/vite/bin/vite.js'
        Start-Process -FilePath $nodePath -ArgumentList ('"' + $vitePath + '"'),'preview','--host','localhost','--port','3000' -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $projectRoot 'logs/frontend.out.log') -RedirectStandardError (Join-Path $projectRoot 'logs/frontend.err.log') | Out-Null
    }
    $frontendReady = $false
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        try {
            $frontendHealth = Invoke-RestMethod 'http://localhost:3000/api/health' -TimeoutSec 2
            if ($frontendHealth.chat_model -eq $modelName -and $frontendHealth.chat_generation -eq 'provisional') { $frontendReady = $true; break }
        } catch { }
        Start-Sleep -Milliseconds 500
    }
    if (-not $frontendReady) { throw 'Frontend startup failed; see logs/frontend.err.log.' }
    Write-Output 'Osama is running at http://localhost:3000 with kareem-hf-provisional:latest (60 policies, 132 facts).'
} catch {
    if ($ownedBackend -and -not $ownedBackend.HasExited) { $ownedBackend.Kill() }
    throw
}
