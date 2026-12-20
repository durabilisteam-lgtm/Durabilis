$ErrorActionPreference = "Stop"

$RepositoryUrl = "https://github.com/durabilisteam-lgtm/Durabilis.git"
$ExpectedRemote = "https://github.com/durabilisteam-lgtm/Durabilis.git"

Write-Host "Durabilis GitHub publisher" -ForegroundColor Cyan
Write-Host "Target: $RepositoryUrl"

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "Git bulunamadi. Git for Windows kurun: https://git-scm.com/download/win"
}

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (-not (Test-Path "README.md") -or -not (Test-Path "wallet/durabilis_cli.py")) {
    throw "You are in the wrong folder: README.md and wallet/durabilis_cli.py were not found."
}

if (-not (Test-Path ".git")) {
    git init -b main
    if ($LASTEXITCODE -ne 0) { throw "git init basarisiz." }
} else {
    $branch = git branch --show-current
    if ($branch -ne "main") {
        git branch -M main
        if ($LASTEXITCODE -ne 0) { throw "main branch ayarlanamadi." }
    }
}

$remote = git remote get-url origin 2>$null
if ($LASTEXITCODE -ne 0 -or -not $remote) {
    git remote add origin $RepositoryUrl
    if ($LASTEXITCODE -ne 0) { throw "origin remote eklenemedi." }
} elseif ($remote -ne $ExpectedRemote) {
    throw "origin baska bir depoya ayarli: $remote . Guvenlik icin otomatik degistirilmedi."
}

git add -A
if ($LASTEXITCODE -ne 0) { throw "git add basarisiz." }

$status = git status --porcelain
if ($status) {
    git commit -m "Add Durabilis wallet source and release workflow"
    if ($LASTEXITCODE -ne 0) { throw "Commit olusturulamadi. Git kullanici adi/e-posta ayarlarini kontrol edin." }
} else {
    Write-Host "There are no file changes that require a new commit." -ForegroundColor Yellow
}

git push -u origin main
if ($LASTEXITCODE -ne 0) {
    throw "Push failed. Check your GitHub authentication and repository write permissions. No force push was performed."
}

Write-Host ""
Write-Host "Yukleme tamamlandi:" -ForegroundColor Green
Write-Host "https://github.com/durabilisteam-lgtm/Durabilis"
Write-Host "Actions: https://github.com/durabilisteam-lgtm/Durabilis/actions"
