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

# Default to stub mode if GEMINI_API_KEY is not present
if (-not (Get-ChildItem Env: | Where-Object { $_.Name -eq 'GEMINI_API_KEY' -and $_.Value })) {
    Write-Host 'GEMINI_API_KEY not found - enabling local stub mode for development'
    Set-Item -Path 'Env:GEMINI_USE_STUB' -Value '1'
}

Write-Host 'Starting Streamlit app...'
streamlit run app.py --server.port 8501