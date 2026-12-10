[CmdletBinding()]
param(
    [string]$Adapter = '',
    [string]$MergedDir = '',
    [string]$Model = '',
    [string]$OllamaName = 'kareem-ft',
    [switch]$Offline
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $projectRoot 'train/.venv/Scripts/python.exe'
if (-not $Adapter) { $Adapter = Join-Path $projectRoot 'train/out/lora_adapter' }
if (-not $MergedDir) { $MergedDir = Join-Path $projectRoot 'train/out/merged_fp16' }
if (-not (Test-Path -LiteralPath $pythonExe)) { throw 'Local venv is missing.' }
if (-not (Test-Path -LiteralPath (Join-Path $Adapter 'adapter_config.json'))) { throw 'A trained adapter is required; smoke adapters are separate.' }
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { throw 'Ollama is not on PATH.' }
$mergeArgs = @((Join-Path $PSScriptRoot 'merge_local.py'), '--adapter', $Adapter, '--output', $MergedDir)
if ($Model) { $mergeArgs += @('--model', $Model) }
if ($Offline) { $mergeArgs += '--offline' }
& $pythonExe @mergeArgs
if ($LASTEXITCODE -ne 0) { throw "CPU merge failed (exit $LASTEXITCODE)." }
$mergedAbsolute = (Resolve-Path -LiteralPath $MergedDir).Path.Replace('\', '/')
$systemText = [IO.File]::ReadAllText((Join-Path $projectRoot 'data/sft/system_prompt.txt'), [Text.Encoding]::UTF8)
if ($systemText.Contains('"""')) { throw 'System prompt contains a triple-quote delimiter.' }
$modelText = 'FROM "' + $mergedAbsolute + '"' + "`n" + 'SYSTEM """' + $systemText + '"""' + "`nPARAMETER temperature 0`n"
$modelFile = Join-Path $MergedDir 'Modelfile'
[IO.File]::WriteAllText($modelFile, $modelText, [Text.UTF8Encoding]::new($false))
& ollama create $OllamaName -q q4_K_M -f $modelFile
if ($LASTEXITCODE -ne 0) { throw "Ollama import/quantization failed (exit $LASTEXITCODE). Keep the merged files and send this error." }
Write-Host "Created local model: $OllamaName"
Write-Host "Next: ollama run $OllamaName"
