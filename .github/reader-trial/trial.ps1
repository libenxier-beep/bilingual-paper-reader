# Runs in a new PowerShell process, with no repository or credential variables.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$base = 'C:\ReaderTrial'
if (!(Test-Path -LiteralPath $base)) {
    New-Item -ItemType Directory $base | Out-Null
}
Set-Location -LiteralPath $base
Copy-Item -LiteralPath "$PSScriptRoot\reading.pdf" -Destination "$base\reading.pdf"
Write-Output ("TRIAL platform=" + [Environment]::OSVersion.VersionString + " powershell=" + $PSVersionTable.PSVersion)
Write-Output ("TRIAL initial files=" + ((Get-ChildItem -Force -Name) -join ','))
Write-Output ("TRIAL input SHA256=" + (Get-FileHash .\reading.pdf -Algorithm SHA256).Hash)
Write-Output ("TRIAL PATH=" + $env:Path)
$tools = 'python','python3','py','pip','pip3','uv','uvx','node','npm','npx','git'
foreach ($name in $tools) {
    $found = Get-Command $name -ErrorAction SilentlyContinue
    if ($found) {throw "Unexpected tool at start: $name ($($found.Source))"}
    Write-Output "ABSENT $name"
}
foreach ($program in @('Google\Chrome\Application\chrome.exe','Microsoft\Edge\Application\msedge.exe')){
    foreach ($loc in @($env:ProgramFiles,${env:ProgramFiles(x86)},$env:LOCALAPPDATA)){
        if ($loc -and (Test-Path "$loc\$program")) { Write-Output "BROWSER $loc\$program" }
    }
}
Write-Output 'TRIAL starting agent commands'
try {
    & "$PSScriptRoot\agent.ps1"
    if (!$?) {throw 'Agent command failed'}
} finally {
    $evidence = "$base\proof"
    New-Item -Path $evidence -ItemType Directory -Force | Out-Null
    foreach ($place in @($base,"$base\job")) {
        if (!(Test-Path -LiteralPath $place)) { continue }
        $dest = if ($place -eq $base) { $evidence } else { "$evidence\job" }
        New-Item -Path $dest -ItemType Directory -Force | Out-Null
        Get-ChildItem -LiteralPath $place -File |
            Where-Object { $_.Extension -in '.jpg','.html','.json','.jsonl' -and !($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
            Copy-Item -Destination $dest
    }
    Write-Output 'TRIAL collected evidence'
    Get-ChildItem -LiteralPath $evidence -Recurse -File -Filter '*.html' |
        ForEach-Object {Write-Output ("TRIAL SHA256 " + $_.Name + " " + (Get-FileHash -LiteralPath $_.FullName).Hash)}
}
