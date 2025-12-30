param(
    [string]$envFile = ".\.env"
)

Write-Host "Loading environment from $envFile (if exists)"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        if ($_ -and -not $_.StartsWith('#')) {
            $parts = $_ -split '='
            if ($parts.Length -ge 2) {
                $name = $parts[0].Trim()
                $value = ($parts[1..($parts.Length-1)] -join '=').Trim()
                Write-Host "Setting env $name"
                Set-Item -Path "Env:$name" -Value $value
            }
        }
    }
}

Write-Host "Starting Skin Disease Detector (React + FastAPI)..."

# Start Backend in a new window
Write-Host "Launching Backend (Port 8000)..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

# Start Frontend in a new window
Write-Host "Launching Frontend (Port 5173)..."
Set-Location frontend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "npm run dev"

Write-Host "Services started! Check the new windows for logs."