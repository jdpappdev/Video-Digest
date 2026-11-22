param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$InputMedia
)

$ErrorActionPreference = 'Stop'
$runtime = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (!(Test-Path $runtime)) { throw 'Project Python runtime is missing. See README.md.' }
$source = (Resolve-Path -LiteralPath $InputMedia).Path
$audio = Join-Path $PSScriptRoot 'work/browser-transcription/input.wav'
$page = 'http://127.0.0.1:8765/browser-transcribe.html'

& $runtime (Join-Path $PSScriptRoot 'scripts/extract_browser_audio.py') $source $audio
if ($LASTEXITCODE -ne 0) { throw 'Could not extract audio. See the error above.' }

$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 8765)
try { $listener.Start(); $listener.Stop() } catch {
    try { $listener.Stop() } catch {}
    throw 'Port 8765 is already in use. Close the other local server and try again.'
}

$server = Start-Process -FilePath $runtime -ArgumentList @(
    (Join-Path $PSScriptRoot 'scripts/browser_transcribe_server.py'),
    '--host', '127.0.0.1', '--port', '8765', '--output-dir',
    (Join-Path $PSScriptRoot 'work/browser-transcription')
) -WindowStyle Hidden -PassThru
try {
    $ready = $false
    for ($i = 0; $i -lt 40; $i++) {
        Start-Sleep -Milliseconds 250
        try {
            $client = [System.Net.Sockets.TcpClient]::new()
            $client.Connect('127.0.0.1', 8765)
            $client.Dispose()
            $ready = $true
            break
        } catch { if ($client) { $client.Dispose() } }
    }
    if (!$ready) { throw 'The local transcription page server did not start.' }
    Start-Process $page
    Write-Host ''
    Write-Host "Audio is ready: $audio"
    Write-Host 'In the browser page, choose that WAV file and start transcription.'
    Write-Host 'The timestamped JSON will be saved to work/browser-transcription.'
    [void](Read-Host 'Press Enter after the transcript is saved to close the local server')
} finally {
    if ($server -and !$server.HasExited) { Stop-Process -Id $server.Id -Force }
}
