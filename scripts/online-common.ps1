function Assert-VerifiedHash([string]$Path,[string]$Expected) {
    if ($Expected -notmatch '^[0-9a-fA-F]{64}$') { throw 'Invalid SHA256 specification' }
    if (!(Test-Path -LiteralPath $Path -PathType Leaf)) { throw "Missing file: $Path" }
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Expected) {
        throw "SHA256 mismatch: $Path"
    }
}
function Get-VerifiedAsset([string]$Url,[string]$Path,[string]$Expected) {
    if ($Url -notmatch '^https://(github\.com|files\.pythonhosted\.org)/') { throw 'Unexpected download host' }
    Write-Host "Downloading $([IO.Path]::GetFileName($Path))..."
    $partial="$Path.part"
    try {
        $downloaded=$false
        for ($attempt=1; $attempt -le 3; $attempt++) {
            & "$env:SystemRoot\System32\curl.exe" --fail --location --silent --show-error --connect-timeout 30 --max-time 600 --proto '=https' --proto-redir '=https' --output $partial $Url
            if ($LASTEXITCODE -eq 0) { $downloaded=$true; break }
            if (Test-Path -LiteralPath $partial) { Remove-Item -LiteralPath $partial -Force }
            if ($attempt -lt 3) { Start-Sleep -Seconds (2*$attempt) }
        }
        if (!$downloaded) { throw "Download failed after 3 attempts: $Url" }
        Assert-VerifiedHash $partial $Expected
        Move-Item -LiteralPath $partial -Destination $Path -Force
    } finally {
        if (Test-Path -LiteralPath $partial) { Remove-Item -LiteralPath $partial -Force }
    }
}
