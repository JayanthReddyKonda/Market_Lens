# =============================================================================
# MarketLens - Production Launcher (Windows PowerShell)
# =============================================================================
# This script starts both the backend and frontend servers with:
# - Health check waiting (frontend waits for backend)
# - Automatic failure detection and shutdown
# - Coordinated service management
# Usage: .\run_all.ps1
# =============================================================================

$ErrorActionPreference = "Continue"

# Configuration
$BACKEND_PORT = 8000
$FRONTEND_PORT = 5173
$HEALTH_CHECK_URL = "http://localhost:$BACKEND_PORT/health"
$HEALTH_CHECK_TIMEOUT = 60  # seconds to wait for backend
$HEALTH_CHECK_INTERVAL = 2  # seconds between checks
$MONITOR_INTERVAL = 5       # seconds between service checks

# Script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $ScriptDir "backend"
$FrontendDir = Join-Path $ScriptDir "frontend"

# Store process IDs for cleanup
$script:BackendProcess = $null
$script:FrontendProcess = $null
$script:IsShuttingDown = $false

# Banner
Write-Host ""
Write-Host "╔═══════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║                   📈 MarketLens Launcher                      ║" -ForegroundColor Cyan
Write-Host "║              Real-Time Event-to-Price Engine                  ║" -ForegroundColor Cyan
Write-Host "╚═══════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# ==================== HELPER FUNCTIONS ====================

function Test-BackendHealth {
    try {
        $response = Invoke-WebRequest -Uri $HEALTH_CHECK_URL -TimeoutSec 3 -UseBasicParsing -ErrorAction SilentlyContinue
        return $response.StatusCode -eq 200
    } catch {
        return $false
    }
}

function Wait-ForBackend {
    param([int]$TimeoutSeconds = 60)
    
    Write-Host "   ⏳ Waiting for backend to be ready..." -ForegroundColor Yellow
    
    $elapsed = 0
    while ($elapsed -lt $TimeoutSeconds) {
        if (Test-BackendHealth) {
            Write-Host "   ✓ Backend is healthy and accepting requests!" -ForegroundColor Green
            return $true
        }
        
        # Check if backend process crashed
        if ($script:BackendProcess -and $script:BackendProcess.HasExited) {
            Write-Host "   ❌ Backend process crashed (Exit code: $($script:BackendProcess.ExitCode))" -ForegroundColor Red
            return $false
        }
        
        Start-Sleep -Seconds $HEALTH_CHECK_INTERVAL
        $elapsed += $HEALTH_CHECK_INTERVAL
        Write-Host "   ... checking ($elapsed/$TimeoutSeconds sec)" -ForegroundColor Gray
    }
    
    Write-Host "   ❌ Backend failed to start within $TimeoutSeconds seconds" -ForegroundColor Red
    return $false
}

function Test-ServiceRunning {
    param([int]$Port)
    
    try {
        $connection = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        return $null -ne $connection
    } catch {
        return $false
    }
}

function Stop-MarketLens {
    if ($script:IsShuttingDown) { return }
    $script:IsShuttingDown = $true
    
    Write-Host "`n🛑 Shutting down MarketLens..." -ForegroundColor Yellow
    
    # Kill the CMD wrapper processes
    if ($script:FrontendProcess -and !$script:FrontendProcess.HasExited) {
        Write-Host "   Stopping frontend..." -ForegroundColor Gray
        Stop-Process -Id $script:FrontendProcess.Id -Force -ErrorAction SilentlyContinue
    }
    
    if ($script:BackendProcess -and !$script:BackendProcess.HasExited) {
        Write-Host "   Stopping backend..." -ForegroundColor Gray
        Stop-Process -Id $script:BackendProcess.Id -Force -ErrorAction SilentlyContinue
    }
    
    # Kill any remaining uvicorn/python processes on backend port
    $pythonProcs = Get-NetTCPConnection -LocalPort $BACKEND_PORT -ErrorAction SilentlyContinue | 
        Select-Object -ExpandProperty OwningProcess | 
        Get-Process -ErrorAction SilentlyContinue
    $pythonProcs | Stop-Process -Force -ErrorAction SilentlyContinue
    
    # Kill any remaining node/vite processes on frontend port
    $nodeProcs = Get-NetTCPConnection -LocalPort $FRONTEND_PORT -ErrorAction SilentlyContinue | 
        Select-Object -ExpandProperty OwningProcess | 
        Get-Process -ErrorAction SilentlyContinue
    $nodeProcs | Stop-Process -Force -ErrorAction SilentlyContinue
    
    Start-Sleep -Seconds 1
    Write-Host "✅ MarketLens stopped." -ForegroundColor Green
}

function Start-ServiceMonitor {
    Write-Host ""
    Write-Host "🔄 Service monitor active - watching for failures..." -ForegroundColor Cyan
    
    while (-not $script:IsShuttingDown) {
        Start-Sleep -Seconds $MONITOR_INTERVAL
        
        # Check backend
        if ($script:BackendProcess.HasExited) {
            Write-Host "`n❌ FAILURE: Backend crashed unexpectedly!" -ForegroundColor Red
            Stop-MarketLens
            return $false
        }
        
        # Check frontend
        if ($script:FrontendProcess.HasExited) {
            Write-Host "`n❌ FAILURE: Frontend crashed unexpectedly!" -ForegroundColor Red
            Stop-MarketLens
            return $false
        }
        
        # Verify services are still listening
        if (-not (Test-ServiceRunning -Port $BACKEND_PORT)) {
            Write-Host "`n⚠️  Backend port $BACKEND_PORT not responding" -ForegroundColor Yellow
        }
        
        if (-not (Test-ServiceRunning -Port $FRONTEND_PORT)) {
            Write-Host "`n⚠️  Frontend port $FRONTEND_PORT not responding" -ForegroundColor Yellow
        }
    }
    return $true
}

# ==================== PRE-FLIGHT CHECKS ====================

# Verify directories exist
if (-not (Test-Path $BackendDir)) {
    Write-Host "❌ Error: Backend directory not found at $BackendDir" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $FrontendDir)) {
    Write-Host "❌ Error: Frontend directory not found at $FrontendDir" -ForegroundColor Red
    exit 1
}

# Check for .env file
$EnvFile = Join-Path $BackendDir ".env"
$EnvExample = Join-Path $BackendDir ".env.example"

if (-not (Test-Path $EnvFile)) {
    Write-Host "⚠️  Warning: .env file not found. Copying from .env.example..." -ForegroundColor Yellow
    if (Test-Path $EnvExample) {
        Copy-Item $EnvExample $EnvFile
        Write-Host "📝 Please edit backend\.env and add your GOOGLE_API_KEY" -ForegroundColor Yellow
    } else {
        Write-Host "❌ Error: .env.example not found" -ForegroundColor Red
        exit 1
    }
}

# Check Docker PostgreSQL
Write-Host "🔍 Checking PostgreSQL..." -ForegroundColor Yellow
$pgContainer = docker ps --filter "name=marketlens_db" --format "{{.Names}}" 2>$null
if ($pgContainer -eq "marketlens_db") {
    Write-Host "   ✓ PostgreSQL container running" -ForegroundColor Green
} else {
    Write-Host "   ❌ PostgreSQL not running!" -ForegroundColor Red
    Write-Host "   Starting PostgreSQL container..." -ForegroundColor Yellow
    
    # Try to start existing container first
    $startResult = docker start marketlens_db 2>$null
    if ($LASTEXITCODE -ne 0) {
        # Create new container
        Write-Host "   Creating new PostgreSQL container..." -ForegroundColor Yellow
        docker run -d --name marketlens_db -e POSTGRES_USER=Cool -e POSTGRES_PASSWORD=Jayanth -e POSTGRES_DB=marketlens -p 5432:5432 -v marketlens_data:/var/lib/postgresql postgres
    }
    
    # Wait for PostgreSQL to be ready
    Write-Host "   ⏳ Waiting for PostgreSQL to initialize..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
    
    $pgContainer = docker ps --filter "name=marketlens_db" --format "{{.Names}}" 2>$null
    if ($pgContainer -ne "marketlens_db") {
        Write-Host "   ❌ Failed to start PostgreSQL" -ForegroundColor Red
        exit 1
    }
    Write-Host "   ✓ PostgreSQL started successfully" -ForegroundColor Green
}

# Check venv
$VenvActivate = Join-Path $BackendDir "venv\Scripts\activate.bat"
if (-not (Test-Path $VenvActivate)) {
    Write-Host "❌ No venv found. Please create it first:" -ForegroundColor Red
    Write-Host "   cd backend && python -m venv venv && venv\Scripts\activate && pip install -r requirements.txt" -ForegroundColor Gray
    exit 1
}

# Check node_modules
$NodeModules = Join-Path $FrontendDir "node_modules"
if (-not (Test-Path $NodeModules)) {
    Write-Host "📦 Installing npm dependencies..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ npm install failed" -ForegroundColor Red
        Pop-Location
        exit 1
    }
    Pop-Location
    Write-Host "   ✓ npm dependencies installed" -ForegroundColor Green
}

# Handle Ctrl+C
[Console]::TreatControlCAsInput = $false
$null = Register-EngineEvent -SourceIdentifier PowerShell.Exiting -Action { Stop-MarketLens }

# ==================== START SERVICES ====================

try {
    # ===== STEP 1: START BACKEND =====
    Write-Host ""
    Write-Host "🚀 [1/3] Starting Backend Server..." -ForegroundColor Green
    
    $backendCmd = "cd /d `"$BackendDir`" && call venv\Scripts\activate.bat && uvicorn main:app --host 0.0.0.0 --port $BACKEND_PORT --reload"
    $script:BackendProcess = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", $backendCmd -PassThru -WindowStyle Normal
    
    Write-Host "   ✓ Backend process started (PID: $($script:BackendProcess.Id))" -ForegroundColor Green
    
    # ===== STEP 2: WAIT FOR BACKEND HEALTH =====
    Write-Host ""
    Write-Host "🔍 [2/3] Waiting for backend health check..." -ForegroundColor Green
    
    $backendReady = Wait-ForBackend -TimeoutSeconds $HEALTH_CHECK_TIMEOUT
    
    if (-not $backendReady) {
        Write-Host ""
        Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Red
        Write-Host "❌ STARTUP FAILED: Backend did not become healthy" -ForegroundColor Red
        Write-Host "   Check the backend window for error messages" -ForegroundColor Yellow
        Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Red
        Stop-MarketLens
        exit 1
    }
    
    # ===== STEP 3: START FRONTEND =====
    Write-Host ""
    Write-Host "🚀 [3/3] Starting Frontend Server..." -ForegroundColor Green
    
    $frontendCmd = "cd /d `"$FrontendDir`" && npm run dev"
    $script:FrontendProcess = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", $frontendCmd -PassThru -WindowStyle Normal
    
    Write-Host "   ✓ Frontend process started (PID: $($script:FrontendProcess.Id))" -ForegroundColor Green
    
    # Wait briefly for frontend to initialize
    Start-Sleep -Seconds 3
    
    # Verify frontend started
    if ($script:FrontendProcess.HasExited) {
        Write-Host ""
        Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Red
        Write-Host "❌ STARTUP FAILED: Frontend crashed on startup" -ForegroundColor Red
        Write-Host "   Exit code: $($script:FrontendProcess.ExitCode)" -ForegroundColor Yellow
        Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Red
        Stop-MarketLens
        exit 1
    }
    
    # ===== SUCCESS - PRINT STATUS =====
    Write-Host ""
    Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Green
    Write-Host "✅ MarketLens is running!" -ForegroundColor Green
    Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Green
    Write-Host ""
    Write-Host "   🖥️  Dashboard:    " -NoNewline; Write-Host "http://localhost:$FRONTEND_PORT" -ForegroundColor Cyan
    Write-Host "   📡  API Docs:     " -NoNewline; Write-Host "http://localhost:$BACKEND_PORT/docs" -ForegroundColor Cyan
    Write-Host "   🔌  WebSocket:    " -NoNewline; Write-Host "ws://localhost:$BACKEND_PORT/ws/alerts" -ForegroundColor Cyan
    Write-Host "   ❤️   Health:       " -NoNewline; Write-Host "http://localhost:$BACKEND_PORT/health" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "   Backend PID:  $($script:BackendProcess.Id)" -ForegroundColor Gray
    Write-Host "   Frontend PID: $($script:FrontendProcess.Id)" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Press Ctrl+C or Enter to stop all servers..." -ForegroundColor Yellow
    Write-Host "═══════════════════════════════════════════════════════════════" -ForegroundColor Cyan
    Write-Host ""
    
    # Start monitoring in background job
    $monitorJob = Start-Job -ScriptBlock {
        param($backendPid, $frontendPid, $interval)
        while ($true) {
            Start-Sleep -Seconds $interval
            $backend = Get-Process -Id $backendPid -ErrorAction SilentlyContinue
            $frontend = Get-Process -Id $frontendPid -ErrorAction SilentlyContinue
            
            if (-not $backend) {
                Write-Output "BACKEND_CRASHED"
                return
            }
            if (-not $frontend) {
                Write-Output "FRONTEND_CRASHED"
                return
            }
        }
    } -ArgumentList $script:BackendProcess.Id, $script:FrontendProcess.Id, $MONITOR_INTERVAL
    
    # Wait for user input or service crash
    while ($true) {
        # Check if user pressed Enter
        if ([Console]::KeyAvailable) {
            $key = [Console]::ReadKey($true)
            if ($key.Key -eq 'Enter') {
                Write-Host "User requested shutdown..." -ForegroundColor Yellow
                break
            }
        }
        
        # Check monitor job for crashes
        if ($monitorJob.State -eq 'Completed') {
            $result = Receive-Job $monitorJob
            if ($result -eq "BACKEND_CRASHED") {
                Write-Host "`n❌ FAILURE: Backend crashed!" -ForegroundColor Red
            } elseif ($result -eq "FRONTEND_CRASHED") {
                Write-Host "`n❌ FAILURE: Frontend crashed!" -ForegroundColor Red
            }
            break
        }
        
        Start-Sleep -Milliseconds 500
    }
    
    Stop-Job $monitorJob -ErrorAction SilentlyContinue
    Remove-Job $monitorJob -ErrorAction SilentlyContinue
    
} catch {
    Write-Host "❌ Error: $_" -ForegroundColor Red
} finally {
    Stop-MarketLens
}
