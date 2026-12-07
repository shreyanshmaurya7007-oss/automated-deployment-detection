param(
    [switch]$Stop
)

$ErrorActionPreference = 'Stop'
$containerName = 'jenkins-docker-agent'
$imageName = 'automated-deployment-jenkins-agent:latest'
$secretDirectory = Join-Path $env:LOCALAPPDATA 'AutomatedDeploymentDetection'
$secretFile = Join-Path $secretDirectory 'jenkins-agent-secret'

if ($Stop) {
    $existingContainer = docker ps -a --filter "name=^/$containerName$" --format '{{.Names}}'
    if ($LASTEXITCODE -ne 0) {
        throw 'Unable to query Docker containers.'
    }
    if ($existingContainer -contains $containerName) {
        docker rm -f $containerName | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw "Unable to remove container $containerName."
        }
    }
    if (Test-Path $secretFile) {
        Remove-Item -LiteralPath $secretFile -Force
    }
    Write-Output 'Stopped the Jenkins Docker agent and removed its local secret file.'
    exit 0
}

$existingContainer = docker ps -a --filter "name=^/$containerName$" --format '{{.Names}}'
if ($LASTEXITCODE -ne 0) {
    throw 'Unable to query Docker containers.'
}
if ($existingContainer -contains $containerName) {
    throw "Container $containerName already exists. Run this script with -Stop before starting it again."
}

docker image inspect $imageName *> $null
if ($LASTEXITCODE -ne 0) {
    docker build -t $imageName -f (Join-Path $PSScriptRoot 'Dockerfile') $PSScriptRoot
    if ($LASTEXITCODE -ne 0) {
        throw 'Failed to build the Jenkins Docker agent image.'
    }
}

$socketGroup = docker run --rm --mount 'type=bind,source=/var/run/docker.sock,target=/var/run/docker.sock' docker:cli sh -c 'stat -c %g /var/run/docker.sock'
if ($LASTEXITCODE -ne 0) {
    throw 'Unable to read the Docker socket group ID.'
}
$socketGroup = "$socketGroup".Trim()
if ($socketGroup -notmatch '^\d+$') {
    throw 'Docker returned an invalid socket group ID.'
}

New-Item -ItemType Directory -Path $secretDirectory -Force | Out-Null
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
& icacls.exe $secretDirectory /inheritance:r /grant:r "${currentUser}:(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw 'Unable to restrict access to the local secret directory.'
}

$secureSecret = Read-Host 'Enter the Jenkins secret for docker-agent-rotated-2 (input is hidden)' -AsSecureString
if ($secureSecret.Length -eq 0) {
    throw 'The Jenkins agent secret cannot be empty.'
}

$secretPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureSecret)
$secretStarted = $false
try {
    $plainSecret = ([Runtime.InteropServices.Marshal]::PtrToStringBSTR($secretPointer)).Trim()
    if ($plainSecret -notmatch '^[A-Fa-f0-9]{64}$') {
        throw 'Enter only the 64-character hexadecimal Jenkins secret for docker-agent-rotated-2, not the command.'
    }

    [IO.File]::WriteAllText($secretFile, $plainSecret, [Text.Encoding]::ASCII)
    $plainSecret = $null

    & icacls.exe $secretFile /inheritance:r /grant:r "${currentUser}:F" | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'Unable to restrict access to the Jenkins secret file.'
    }

    $dockerArguments = @(
        'run', '-d',
        '--name', $containerName,
        '--restart', 'unless-stopped',
        '--network', 'bridge',
        '--group-add', $socketGroup,
        '--mount', 'type=bind,source=/var/run/docker.sock,target=/var/run/docker.sock',
        '--mount', "type=bind,source=$secretFile,target=/run/secrets/jenkins-agent-secret,readonly",
        '--env', 'JENKINS_URL=http://172.17.0.2:8080/',
        '--env', 'JENKINS_AGENT_NAME=docker-agent-rotated-2',
        '--env', 'JENKINS_AGENT_WORKDIR=/home/jenkins/agent',
        '--env', 'JENKINS_WEB_SOCKET=true',
        $imageName
    )
    docker @dockerArguments
    if ($LASTEXITCODE -ne 0) {
        throw 'Failed to start the Jenkins Docker agent container.'
    }
    $secretStarted = $true
}
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($secretPointer)
    $secureSecret.Dispose()
    if (-not $secretStarted -and (Test-Path $secretFile)) {
        Remove-Item -LiteralPath $secretFile -Force
    }
}

Write-Output "Started $containerName. The Jenkins secret is not printed and remains outside the repository."
Write-Output "When finished, run: .\jenkins-agent\run-agent.ps1 -Stop"
