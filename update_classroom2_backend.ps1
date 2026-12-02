$ErrorActionPreference = "Stop"

$root = Get-Location
$api = Join-Path $root "api"

if (-not (Test-Path $api)) {
    throw "api folder was not found. Run this script from C:\Users\Dell\Desktop\UNSCCDC_BRAIN."
}

foreach ($required in @("classroom_models.py", "classroom_views.py", "classroom_admin.py")) {
    if (-not (Test-Path (Join-Path $api $required))) {
        throw "Missing $required. Copy the three classroom files into api\ first."
    }
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$modelsPath = Join-Path $api "models.py"
$adminPath = Join-Path $api "admin.py"
$urlsPath = Join-Path $api "urls.py"

Copy-Item $modelsPath "$modelsPath.classroom2_backup_$stamp" -Force
Copy-Item $adminPath "$adminPath.classroom2_backup_$stamp" -Force
Copy-Item $urlsPath "$urlsPath.classroom2_backup_$stamp" -Force

$models = Get-Content -Raw -Encoding UTF8 $modelsPath
if ($models -notmatch "classroom_models") {
    Add-Content -Path $modelsPath -Value @"

# Classroom 2.0 models
from .classroom_models import (
    ClassroomAttendance,
    ClassroomJoinRequest,
    ClassroomRecording,
    ClassroomSession,
)
"@
}

$admin = Get-Content -Raw -Encoding UTF8 $adminPath
if ($admin -notmatch "classroom_admin") {
    Add-Content -Path $adminPath -Value @"

# Classroom 2.0 admin registrations
from . import classroom_admin
"@
}

$urls = Get-Content -Raw -Encoding UTF8 $urlsPath
$importLine = "from .classroom_views import classroom_create, classroom_info, classroom_join_request, classroom_join_status, classroom_requests, classroom_decision, classroom_settings, classroom_end, classroom_token, classroom_recording_list"
if ($urls -notmatch "from \.classroom_views import") {
    $marker = "urlpatterns = ["
    $idx = $urls.IndexOf($marker)
    if ($idx -lt 0) { throw "Could not find urlpatterns in api\urls.py." }
    $urls = $urls.Substring(0, $idx) + $importLine + "`r`n`r`n" + $urls.Substring($idx)
}

$urls = $urls.Replace(
    "path('classroom/token/', views.classroom_token),",
    "path('classroom/token/', classroom_token),"
)

if ($urls -notmatch "path\('classroom/create/'") {
    $urls += @"

# Classroom 2.0
urlpatterns += [
    path('classroom/create/', classroom_create),
    path('classroom/info/', classroom_info),
    path('classroom/join-request/', classroom_join_request),
    path('classroom/join-status/', classroom_join_status),
    path('classroom/requests/', classroom_requests),
    path('classroom/decision/', classroom_decision),
    path('classroom/settings/', classroom_settings),
    path('classroom/end/', classroom_end),
    path('classroom/recordings/', classroom_recording_list),
]
"@
}

[IO.File]::WriteAllText($urlsPath, $urls, (New-Object System.Text.UTF8Encoding($false)))

Write-Host ""
Write-Host "CLASSROOM 2.0 BACKEND INTEGRATED." -ForegroundColor Green
Write-Host "Backups created with timestamp: $stamp" -ForegroundColor Cyan
Write-Host ""
Write-Host "Run next:"
Write-Host "  python manage.py makemigrations api"
Write-Host "  python manage.py migrate"
Write-Host "  python manage.py check"
