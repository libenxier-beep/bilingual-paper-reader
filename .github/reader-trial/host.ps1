$ErrorActionPreference = 'Stop'
$h = 'C:\ReaderHarness'
New-Item -ItemType Directory -Path $h | Out-Null
Copy-Item -Path "$PSScriptRoot\*" -Destination $h
if ($env:TRIAL_KIND -eq 'container') {
    $image = 'mcr.microsoft.com/windows/server:ltsc2025'
    # Some hosted VMs start the daemon after the job begins.
    $service = Get-Service docker
    if ($service.Status -eq 'Stopped') { Start-Service docker }
    $service.WaitForStatus('Running', [TimeSpan]::FromSeconds(60))
    for ($i=0; $i -lt 12; $i++) {
        docker info --format '{{.OSType}}'
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 5
    }
    docker version --format '{{.Server.Os}} {{.Server.Version}}'
    if ($LASTEXITCODE) { throw 'Windows containers unavailable' }
    docker pull $image
    if ($LASTEXITCODE) { throw 'Cannot retrieve the clean Windows image' }
    docker image inspect $image --format '{{.Id}} {{.OsVersion}}'
    docker create --name freshreader --isolation=process --user ContainerUser --volume "${h}:C:\ReaderHarness:ro" $image powershell.exe -NoLogo -NoProfile -NonInteractive -File C:\ReaderHarness\trial.ps1
    if ($LASTEXITCODE) { throw 'Cannot create isolated Windows environment' }
    docker start --attach freshreader
    $code = docker inspect freshreader --format '{{.State.ExitCode}}'
    Write-Host "TRIAL container exit=$code"
    if ($code -ne '0') { throw "Trial exited $code" }
} else {
    # The hosted VM contains developer tools. Give this process a fresh home and
    # only built-in Windows commands. Disallow discovery of preinstalled Python.
    $homeDir = 'C:\TrialUser'
    foreach ($dir in @('AppData\Local','AppData\Roaming','Temp')) {
        New-Item -ItemType Directory -Path "$homeDir\$dir" -Force | Out-Null
    }
    $ps = New-Object System.Diagnostics.ProcessStartInfo
    $ps.FileName = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $ps.Arguments = '-NoLogo -NoProfile -NonInteractive -File C:\ReaderHarness\trial.ps1'
    $ps.WorkingDirectory = $h
    $ps.UseShellExecute = $false
    $ps.EnvironmentVariables.Clear()
    foreach ($key in @('SystemRoot','WINDIR','SystemDrive','COMSPEC','PATHEXT','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS','ProgramFiles','ProgramFiles(x86)','ProgramW6432','ProgramData','ALLUSERSPROFILE','CommonProgramFiles','CommonProgramFiles(x86)','COMPUTERNAME','USERNAME','USERDOMAIN','PUBLIC')) {
        $value = [Environment]::GetEnvironmentVariable($key)
        if ($value) { $ps.EnvironmentVariables[$key] = $value }
    }
    $ps.EnvironmentVariables['PATH'] = "$env:SystemRoot\System32;$env:SystemRoot\System32\WindowsPowerShell\v1.0"
    $ps.EnvironmentVariables['USERPROFILE'] = $homeDir
    $ps.EnvironmentVariables['HOME'] = $homeDir
    $ps.EnvironmentVariables['LOCALAPPDATA'] = "$homeDir\AppData\Local"
    $ps.EnvironmentVariables['APPDATA'] = "$homeDir\AppData\Roaming"
    $ps.EnvironmentVariables['TEMP'] = "$homeDir\Temp"
    $ps.EnvironmentVariables['TMP'] = "$homeDir\Temp"
    $ps.EnvironmentVariables['UV_MANAGED_PYTHON'] = '1'
    $p = [System.Diagnostics.Process]::Start($ps)
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) {throw "Trial exited $($p.ExitCode)"}
}
