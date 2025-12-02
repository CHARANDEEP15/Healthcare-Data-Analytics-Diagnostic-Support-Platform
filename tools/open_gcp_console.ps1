<#
PowerShell helper: open_gcp_console.ps1
Opens the Google Cloud Console 'Credentials' page for a given project.
Usage:
  - Provide project id as first arg:
      .\open_gcp_console.ps1 my-gcp-project-id
  - Or set env var `GCP_PROJECT` or `GOOGLE_CLOUD_PROJECT` and run:
      .\open_gcp_console.ps1
#>
param(
    [string]$projectId = $null
)

if (-not $projectId) {
    if ($env:GCP_PROJECT) { $projectId = $env:GCP_PROJECT }
    elseif ($env:GOOGLE_CLOUD_PROJECT) { $projectId = $env:GOOGLE_CLOUD_PROJECT }
}

if (-not $projectId) {
    Write-Host "Google Cloud Project ID not found in env; please enter project id:" -NoNewline
    $projectId = Read-Host
}

$openUrl = "https://console.cloud.google.com/apis/credentials?project=$projectId"
Write-Host "Opening Google Cloud Console Credentials for project: $projectId"
Start-Process $openUrl
