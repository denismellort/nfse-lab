<#
.SYNOPSIS
    Orquestra o ambiente local de demonstração do NFS-e Lab.

.DESCRIPTION
    Apenas encadeia comandos Django visíveis: migrate -> setup_demo -> runserver.
    NENHUMA lógica de dados vive aqui — ela fica no management command setup_demo.
    Deixe este terminal aberto enquanto usa o site; CTRL+C encerra o servidor.

.PARAMETER Reset
    Repassa "--reset --yes" ao setup_demo (limpeza seletiva + reconstrução).

.PARAMETER ResetAll
    Repassa "--reset-all --yes" ao setup_demo (limpeza total local com backup).

.PARAMETER Port
    Porta do runserver (default 8000).

.PARAMETER Password
    Repassa "--password <valor>" ao setup_demo.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start_demo.ps1 -Reset -Port 8001
#>
[CmdletBinding()]
param(
    [switch]$Reset,
    [switch]$ResetAll,
    [int]$Port = 8000,
    [string]$Password
)

$ErrorActionPreference = "Stop"

if ($Reset -and $ResetAll) {
    throw "-Reset e -ResetAll sao mutuamente exclusivos."
}

# Executável Python da venv (dispensa 'ativar' a venv).
$python = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"
$manage = Join-Path $PSScriptRoot "..\manage.py"

function Invoke-Step($arguments) {
    Write-Host ">> $python $($arguments -join ' ')" -ForegroundColor Cyan
    & $python @arguments
}

# 1) Migrações.
Invoke-Step @($manage, "migrate")

# 2) setup_demo com as flags escolhidas.
$demoArgs = @($manage, "setup_demo")
if ($Reset)    { $demoArgs += @("--reset", "--yes") }
if ($ResetAll) { $demoArgs += @("--reset-all", "--yes") }
if ($Password) { $demoArgs += @("--password", $Password) }
Invoke-Step $demoArgs

# 3) Servidor (mantenha este terminal aberto; CTRL+C encerra).
Write-Host "Abra http://127.0.0.1:$Port/ no navegador (CTRL+C encerra)." -ForegroundColor Green
Invoke-Step @($manage, "runserver", "127.0.0.1:$Port")
