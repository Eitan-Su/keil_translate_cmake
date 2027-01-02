param([Parameter(Mandatory)] [ValidateSet('unsigned', 'authenticode')] [string] $Mode)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location (Join-Path $PSScriptRoot '..')
$metadata = Get-Content -Raw package.json | ConvertFrom-Json
$prefix = "release/$($metadata.name)-$($metadata.version)-win-x64"
$folder = 'release/win-unpacked'
$app = "$folder/$($metadata.productName).exe"
$installer = "$prefix.exe"
foreach ($file in @($app, $installer, "$prefix.zip")) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing file $file" }
}
if ((Get-Item -LiteralPath $app).VersionInfo.ProductName -ne $metadata.productName) {
    throw "Incorrect Windows product name for $app"
}
function Assert-PackageSignature([string] $File) {
    $signature = Get-AuthenticodeSignature -LiteralPath $File
    if ($Mode -eq 'unsigned') {
        if ($signature.Status -ne 'NotSigned') { throw "Unexpected signature for $File ($($signature.Status))" }
        return
    }
    if ($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate) {
        throw "Invalid or untimestamped Windows signature for $File"
    }
    Write-Host "Verified Authenticode signature and timestamp for $File"
}

Assert-PackageSignature $installer
$archive = Join-Path $env:RUNNER_TEMP 'windows-archive'
Expand-Archive -LiteralPath "$prefix.zip" -DestinationPath $archive
foreach ($base in @($folder, $archive)) {
    Assert-PackageSignature "$base/$($metadata.productName).exe"
    Assert-PackageSignature "$base/resources/bin/keilforge.exe"
    Assert-PackageSignature "$base/resources/bin/keilforge-engine/keilforge-engine.exe"
}
Set-Content -LiteralPath 'release/SIGNING.txt' -Value $Mode -Encoding utf8NoBOM
