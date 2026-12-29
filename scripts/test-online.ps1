$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
. "$root/scripts/online-common.ps1"
$fixture=Join-Path ([IO.Path]::GetTempPath()) ("codefable-hash-"+[guid]::NewGuid().ToString("N")+".txt")
try {
    [IO.File]::WriteAllText($fixture,'abc',[Text.Encoding]::ASCII)
    Assert-VerifiedHash $fixture 'BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD'
    $failed=$false
    try { Assert-VerifiedHash $fixture ('0'*64) } catch { $failed=$true }
    if (-not $failed) { throw 'Hash mismatch was accepted' }
    Write-Output 'PASS: correct package accepted, altered package rejected'
} finally { Remove-Item -LiteralPath $fixture -Force -ErrorAction SilentlyContinue }
