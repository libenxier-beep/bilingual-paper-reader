$ErrorActionPreference = 'Stop'
$out = Join-Path $env:RUNNER_TEMP 'trial-result'
if ($env:TRIAL_KIND -eq 'container') {
    docker cp 'freshreader:C:\ReaderTrial\proof' $out
    if ($LASTEXITCODE) { Write-Warning 'Container returned no files' }
} elseif (Test-Path 'C:\ReaderTrial\proof') {
    Copy-Item 'C:\ReaderTrial\proof' $out -Recurse
}
exit 0
