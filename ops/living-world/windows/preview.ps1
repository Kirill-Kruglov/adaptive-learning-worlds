[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('Build', 'Start', 'Status', 'Stop', 'Restart', 'Update')]
    [string]$Action = 'Status',
    [ValidateRange(1024, 65535)]
    [int]$Port = 4173,
    [string]$LanAddress,
    [string]$TlsCertificate,
    [string]$TlsKey,
    [string]$NodePath,
    [string]$PnpmPath,
    [switch]$Offline
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..')).Path
$stateDir = Join-Path $repo 'build\living-world'
$serverScript = Join-Path $PSScriptRoot 'preview.mjs'
$activePath = Join-Path $stateDir 'active.txt'
$processPath = Join-Path $stateDir 'process.json'
$runtime = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies'
$nodeHint = if ($NodePath) { $NodePath } else { $env:POND_NODE }
$pnpmHint = if ($PnpmPath) { $PnpmPath } else { $env:POND_PNPM }
$launcherOptions = $PSBoundParameters

function Find-File($paths) {
    foreach ($path in $paths) {
        if ($path -and (Test-Path -LiteralPath $path -PathType Leaf)) {
            return (Resolve-Path -LiteralPath $path).Path
        }
    }
}

function Get-Node {
    $fromPath = Get-Command node.exe -ErrorAction SilentlyContinue
    $candidates = if ($nodeHint) { @($nodeHint) } else {
        @(
            (Join-Path $runtime 'node\bin\node.exe')
            $(if ($fromPath) { $fromPath.Source })
            (Join-Path $env:ProgramFiles 'nodejs\node.exe')
        )
    }
    foreach ($candidate in $candidates) {
        $exe = Find-File @($candidate)
        if (-not $exe) { continue }
        $version = & $exe --version
        if ($LASTEXITCODE -eq 0 -and $version -match '^v24\.') { return $exe }
    }
    throw 'Node.js 24 is required. Use -NodePath with an existing Node 24 node.exe, or request approval to provision Node.'
}

function Get-Pnpm($node) {
    $fromPath = Get-Command pnpm.cmd,pnpm.exe -ErrorAction SilentlyContinue | Select-Object -First 1
    $candidates = if ($pnpmHint) { @($pnpmHint) } else {
        @(
            (Join-Path (Split-Path -Parent $node) '..\node_modules\pnpm\bin\pnpm.mjs')
            (Join-Path $runtime 'node\node_modules\pnpm\bin\pnpm.mjs')
            $(if ($fromPath) { $fromPath.Source })
        )
    }
    foreach ($candidate in $candidates) {
        $exe = Find-File @($candidate)
        if (-not $exe) { continue }
        $program = $exe
        $args = @('--version')
        if ($exe -match '\.(m?js)$') {
            $program = $node
            $args = @($exe) + $args
        }
        $version = & $program @args
        if ($LASTEXITCODE -eq 0 -and $version -eq '11.25.0') {
            if ($program -eq $node) { return @($program, $exe) }
            return $program
        }
    }
    throw 'pnpm 11.25.0 is required for builds. Use -PnpmPath with that exact pnpm.mjs, pnpm.cmd or pnpm.exe. Start and restart reuse an existing build.'
}

function Invoke-Pnpm($tool, $arguments) {
    $pnpmArguments = @($tool | Select-Object -Skip 1) + $arguments
    & $tool[0] @pnpmArguments | Out-Host
    if ($LASTEXITCODE -ne 0) {
        throw "pnpm $($arguments[0]) failed (exit $LASTEXITCODE). For missing dependencies, check the store or rerun without -Offline with registry access."
    }
}

function Get-Active {
    if (Test-Path -LiteralPath $activePath -PathType Leaf) {
        $revision = (Get-Content -LiteralPath $activePath -Raw).Trim()
        if ($revision -match '^[a-f0-9]{40}$') { return $revision }
        throw "Invalid active revision in $activePath."
    }
}

function Set-Active($revision) {
    $next = "$activePath.next"
    Set-Content -LiteralPath $next -Value $revision -Encoding Ascii
    Move-Item -LiteralPath $next -Destination $activePath -Force
}

function Test-Release($release) {
    (Test-Path -LiteralPath (Join-Path $release 'build.ready') -PathType Leaf) -and
    (Test-Path -LiteralPath (Join-Path $release 'dist\index.html') -PathType Leaf) -and
    (Test-Path -LiteralPath (Join-Path $release 'node_modules\vite\package.json') -PathType Leaf)
}

function Build-Release([switch]$Fetch) {
    $git = Get-Command git.exe -ErrorAction SilentlyContinue
    if (-not $git) { throw 'Git is required to build from main. Put an existing Git on PATH or request approval to provision it.' }
    if ($Fetch) {
        & $git.Source -C $repo fetch origin main | Out-Host
        if ($LASTEXITCODE -ne 0) { throw 'Could not fetch origin/main. Check GitHub access. The existing preview is unchanged.' }
    }
    $revision = & $git.Source -C $repo rev-parse --verify 'origin/main^{commit}'
    if ($LASTEXITCODE -ne 0 -or $revision -notmatch '^[a-f0-9]{40}$') {
        throw 'No valid origin/main revision. Run Update with GitHub access.'
    }
    $releases = Join-Path $stateDir 'releases'
    $release = Join-Path $releases $revision
    if (Test-Release $release) {
        Write-Host "Reusing production build $revision"
        return $revision
    }
    $node = Get-Node
    $savedPath = $env:Path
    $env:Path = "$(Split-Path -Parent $node);$savedPath"
    try {
        $pnpm = @(Get-Pnpm $node)
        # pnpm's Windows junction targets are absolute. Build in the final directory and publish only on success.
        $null = New-Item -ItemType Directory -Path $release -Force
        $archive = Join-Path $release 'source.zip'
        & $git.Source -C $repo archive --format=zip "--output=$archive" ($revision + ':prototypes/living-world') | Out-Host
        if ($LASTEXITCODE -ne 0) { throw "Could not export Living World at $revision." }
        Expand-Archive -LiteralPath $archive -DestinationPath $release -Force
        Remove-Item -LiteralPath $archive
        Push-Location -LiteralPath $release
        try {
            $mode = if ($Offline) { '--offline' } else { '--prefer-offline' }
            Invoke-Pnpm $pnpm @('install', '--frozen-lockfile', $mode)
            Invoke-Pnpm $pnpm @('run', 'build')
            if (-not (Test-Path -LiteralPath (Join-Path $release 'dist\index.html') -PathType Leaf)) {
                throw "Build produced no dist/index.html in $release."
            }
        } finally { Pop-Location }
        Set-Content -LiteralPath (Join-Path $release 'build.ready') -Value $revision -Encoding Ascii
        Write-Host "Built production revision $revision"
        return $revision
    } finally { $env:Path = $savedPath }
}

function Get-OwnedProcess($record) {
    if (-not $record) { return }
    $process = Get-Process -Id $record.pid -ErrorAction SilentlyContinue
    if ($process -and $process.StartTime.ToUniversalTime().Ticks.ToString() -eq $record.startTicks) {
        return $process
    }
}

function Read-Record {
    if (Test-Path -LiteralPath $processPath -PathType Leaf) {
        return Get-Content -LiteralPath $processPath -Raw | ConvertFrom-Json
    }
}

function Get-Settings($previous) {
    $settings = [ordered]@{ port = $Port; lanAddress = $LanAddress; prefix = $null; tlsCertificate = $TlsCertificate; tlsKey = $TlsKey }
    if ($previous) {
        foreach ($name in @('port', 'lanAddress', 'tlsCertificate', 'tlsKey')) {
            if (-not $launcherOptions.ContainsKey($name)) { $settings[$name] = $previous.$name }
        }
    }
    if ([bool]$settings.tlsCertificate -ne [bool]$settings.tlsKey) {
        throw 'Supply both -TlsCertificate and -TlsKey as PEM files for LAN HTTPS.'
    }
    if ($settings.tlsCertificate -and -not $settings.lanAddress) {
        throw 'LAN TLS requires -LanAddress. Desktop preview always uses HTTP on loopback.'
    }
    if ($settings.lanAddress) {
        $ip = $null
        if (-not ([Net.IPAddress]::TryParse($settings.lanAddress, [ref]$ip)) -or $ip.AddressFamily -ne 'InterNetwork' -or $ip.ToString() -ne $settings.lanAddress) {
            throw '-LanAddress must be a specific private IPv4 address assigned to this PC.'
        }
        $bytes = $ip.GetAddressBytes()
        if (-not ($bytes[0] -eq 10 -or ($bytes[0] -eq 172 -and $bytes[1] -in 16..31) -or ($bytes[0] -eq 192 -and $bytes[1] -eq 168))) {
            throw 'LAN binding accepts RFC 1918 IPv4 addresses only. Omit -LanAddress for loopback only.'
        }
        $adapter = Get-NetIPAddress -AddressFamily IPv4 -IPAddress $settings.lanAddress -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $adapter) {
            throw "LAN address $($settings.lanAddress) is not available. Check ipconfig and specify the current local IPv4 address."
        }
        $settings.prefix = $adapter.PrefixLength
    }
    foreach ($name in @('tlsCertificate', 'tlsKey')) {
        if ($settings[$name]) {
            $file = Find-File @($settings[$name])
            if (-not $file) { throw "File for $name not found: $($settings[$name])" }
            $settings[$name] = $file
        }
    }
    return $settings
}

function Show-Status($record) {
    if (-not (Get-OwnedProcess $record)) {
        Write-Host "Stopped. Prepared revision: $(Get-Active)"
        return
    }
    Write-Host "Running revision $($record.revision) (PID $($record.pid))"
    Write-Host "Desktop: http://127.0.0.1:$($record.settings.port)/"
    if ($record.settings.lanAddress) {
        $protocol = if ($record.settings.tlsCertificate) { 'https' } else { 'http' }
        Write-Host "LAN: $($protocol)://$($record.settings.lanAddress):$($record.settings.port)/"
    }
    Write-Host "Logs: $(Join-Path $stateDir 'preview.stdout.log') and preview.stderr.log"
}

function Start-Preview($revision, $settings) {
    if (-not $revision) { throw 'No production build selected. Run Build or Update first.' }
    $release = Join-Path (Join-Path $stateDir 'releases') $revision
    if (-not (Test-Release $release)) {
        throw "Release $revision is incomplete. Move the damaged release aside and run Build."
    }
    $node = Get-Node
    $configPath = Join-Path $stateDir 'preview.json'
    $stdout = Join-Path $stateDir 'preview.stdout.log'
    $stderr = Join-Path $stateDir 'preview.stderr.log'
    $config = @{ root = $release; settings = $settings; revision = $revision } | ConvertTo-Json -Depth 4
    [IO.File]::WriteAllText($configPath, $config)
    $launch = @{
        FilePath = $node
        ArgumentList = ('"{0}" "{1}"' -f $serverScript, $configPath)
        WorkingDirectory = $release
        WindowStyle = 'Hidden'
        RedirectStandardOutput = $stdout
        RedirectStandardError = $stderr
        PassThru = $true
    }
    $process = Start-Process @launch
    $record = @{ pid = $process.Id; startTicks = $process.StartTime.ToUniversalTime().Ticks.ToString(); revision = $revision; settings = $settings }
    $record | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $processPath -Encoding UTF8
    $desktop = "http://127.0.0.1:$($settings.port)/"
    for ($attempt = 0; $attempt -lt 25; $attempt++) {
        if (-not (Get-OwnedProcess $record)) { break }
        try {
            $response = Invoke-WebRequest -Uri $desktop -TimeoutSec 2 -UseBasicParsing
            if ($response.StatusCode -eq 200 -and $response.Headers['X-Living-World-Revision'] -eq $revision) {
                Show-Status $record
                return
            }
        } catch {
            Start-Sleep -Milliseconds 200
        }
    }
    Stop-Preview $record
    $detail = (Get-Content -LiteralPath $stderr -Tail 8) -join ' '
    throw "Preview failed its startup probe on $desktop. Check whether port $($settings.port) is already in use or use -Port. $detail"
}

function Stop-Preview($record) {
    $process = Get-OwnedProcess $record
    if ($process) {
        Stop-Process -Id $process.Id
        if (-not $process.WaitForExit(5000)) { throw "Preview PID $($process.Id) is still running. Check it before restarting." }
    }
    if (Test-Path -LiteralPath $processPath -PathType Leaf) { Remove-Item -LiteralPath $processPath }
}

$null = New-Item -ItemType Directory -Path $stateDir -Force
try {
    $lock = [IO.File]::Open((Join-Path $stateDir 'launcher.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
} catch {
    throw 'Another Living World launcher command is running. Wait for it to finish and retry.'
}
try {
    $previous = Read-Record
    $running = Get-OwnedProcess $previous
    switch ($Action) {
        'Status' { Show-Status $previous }
        'Stop' { Stop-Preview $previous; Show-Status $null }
        'Build' { Set-Active (Build-Release) }
        'Start' {
            if ($running) { Show-Status $previous; break }
            if (-not $launcherOptions.ContainsKey('LanAddress')) {
                $LanAddress = $env:POND_PREVIEW_HOST
            }
            Start-Preview (Get-Active) (Get-Settings)
        }
        'Restart' {
            $settings = Get-Settings $(if ($running) { $previous.settings })
            Stop-Preview $previous
            Start-Preview (Get-Active) $settings
        }
        'Update' {
            $revision = Build-Release -Fetch
            if ($running -and $previous.revision -ne $revision) {
                $settings = Get-Settings $previous.settings
                Stop-Preview $previous
                try { Start-Preview $revision $settings }
                catch {
                    Write-Warning 'The new preview failed. Restoring the previously running build.'
                    Start-Preview $previous.revision $previous.settings
                    throw
                }
            }
            Set-Active $revision
            if (-not $running) { Write-Host 'Update prepared. Run Start to launch it.' }
            elseif ($previous.revision -eq $revision) { Show-Status $previous }
        }
    }
} finally { $lock.Dispose() }
