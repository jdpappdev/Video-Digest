"""Run the local browser transcription flow without a PowerShell script."""
from pathlib import Path
import socket
import subprocess
import sys
import time
import webbrowser


def main():
    root = Path(__file__).resolve().parents[1]
    runtime = root / '.venv' / 'Scripts' / 'python.exe'
    if not runtime.is_file():
        raise SystemExit('Project Python runtime is missing. See README.md.')
    if len(sys.argv) != 2:
        raise SystemExit('Usage: transcribe-browser.cmd "C:\\path\\to\\video.mp4"')
    source = Path(sys.argv[1]).expanduser().resolve()
    if not source.is_file():
        raise SystemExit(f'Input media file not found: {source}')

    work = root / 'work' / 'browser-transcription'
    audio = work / 'input.wav'
    work.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([str(runtime), str(root / 'scripts' / 'extract_browser_audio.py'), str(source), str(audio)])
    if result.returncode:
        raise SystemExit(result.returncode)

    log = (work / 'server.log').open('a', encoding='utf-8')
    server = subprocess.Popen([
        str(runtime), str(root / 'scripts' / 'browser_transcribe_server.py'),
        '--host', '127.0.0.1', '--port', '8765', '--output-dir', str(work),
    ], cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        ready = False
        for _ in range(60):
            if server.poll() is not None:
                break
            try:
                with socket.create_connection(('127.0.0.1', 8765), timeout=0.5):
                    ready = True
                    break
            except OSError:
                time.sleep(0.25)
        if not ready:
            tail = (work / 'server.log').read_text(encoding='utf-8', errors='replace')[-1500:]
            raise SystemExit('Local page server did not start. Details:\n' + tail)

        page = 'http://127.0.0.1:8765/browser-transcribe.html'
        webbrowser.open(page)
        print(f'Audio ready: {audio}')
        print('Choose that WAV file in the browser, then start transcription.')
        print(f'Timestamped JSON will be saved under: {work}')
        print('This window will close the local server automatically after the transcript saves. Press Ctrl+C to cancel.')
        while server.poll() is None:
            time.sleep(0.5)
        if server.returncode == 0:
            print('Transcript saved; local server closed.')
        else:
            tail = (work / 'server.log').read_text(encoding='utf-8', errors='replace')[-1500:]
            raise SystemExit('Local server stopped. Details:\n' + tail)
    except KeyboardInterrupt:
        print('\nClosing the local transcription server.')
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
        log.close()


if __name__ == '__main__':
    main()
