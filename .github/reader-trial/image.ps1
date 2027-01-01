$ErrorActionPreference = 'Stop'
$image = 'mcr.microsoft.com/windows/servercore:ltsc2025'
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
