$ErrorActionPreference = 'Stop'
$sourceDirectory = $PSScriptRoot
$targetDirectory = Join-Path $env:APPDATA 'Autodesk\Autodesk Fusion 360\API\AddIns\SketchCurveCleanerLocalizedAddIn'
$filesToInstall = @('SketchCurveCleanerLocalizedAddIn.py', 'SketchCurveCleanerLocalizedAddIn.manifest', 'README.md', 'CHANGELOG.md', 'LICENSE')
foreach ($fileName in $filesToInstall) {
    if (-not (Test-Path -LiteralPath (Join-Path $sourceDirectory $fileName) -PathType Leaf)) { throw "Missing package file: $fileName" }
}
if ([IO.Path]::GetFullPath($sourceDirectory).TrimEnd('\') -eq [IO.Path]::GetFullPath($targetDirectory).TrimEnd('\')) {
    Write-Output 'The package is already in the Fusion AddIns folder. Restart the add-in to load it.'
    exit 0
}
$backupDirectory = Join-Path $env:APPDATA ('SketchCurveCleaner\backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backupDirectory -Force | Out-Null
New-Item -ItemType Directory -Path $targetDirectory -Force | Out-Null
foreach ($fileName in $filesToInstall) {
    $installedFile = Join-Path $targetDirectory $fileName
    if (Test-Path -LiteralPath $installedFile) { Copy-Item -LiteralPath $installedFile -Destination (Join-Path $backupDirectory $fileName) }
}
try {
    foreach ($fileName in $filesToInstall) {
        $sourceFile = Join-Path $sourceDirectory $fileName
        $installedFile = Join-Path $targetDirectory $fileName
        Copy-Item -LiteralPath $sourceFile -Destination $installedFile -Force
        if ((Get-FileHash -LiteralPath $sourceFile).Hash -ne (Get-FileHash -LiteralPath $installedFile).Hash) { throw "Copy verification failed: $fileName" }
    }
} catch {
    foreach ($fileName in $filesToInstall) {
        $backupFile = Join-Path $backupDirectory $fileName
        if (Test-Path -LiteralPath $backupFile) { Copy-Item -LiteralPath $backupFile -Destination (Join-Path $targetDirectory $fileName) -Force }
    }
    throw
}
Write-Output 'Sketch Curve Cleaner 3.0.0 installed. Restart the add-in in Fusion.'
Write-Output "Backup: $backupDirectory"
Write-Output "Installed: $targetDirectory"
