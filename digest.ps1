$runtime = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (!(Test-Path $runtime)) { throw 'Project Python runtime missing. Run: py -3 -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt' }
& $runtime (Join-Path $PSScriptRoot 'scripts/digest.py') @args
exit $LASTEXITCODE
