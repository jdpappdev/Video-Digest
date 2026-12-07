"""Serve the local browser transcription page and accept its JSON result."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import re
import sys
import threading


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    page_dir = Path(__file__).resolve().parent
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = threading.Event()

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *handler_args, **handler_kwargs):
            super().__init__(*handler_args, directory=str(page_dir), **handler_kwargs)

        def do_POST(self):
            if self.path != '/save-transcript':
                self.send_error(404)
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 20 * 1024 * 1024:
                    raise ValueError('Invalid transcript size.')
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError('Transcript must be a JSON object.')
                segments = data.get('segments')
                if not isinstance(segments, list) or not segments:
                    raise ValueError('Transcript has no segments.')
                for segment in segments:
                    if (not isinstance(segment, dict) or not isinstance(segment.get('text'), str)
                            or not math.isfinite(segment.get('start')) or segment['start'] < 0
                            or not math.isfinite(segment.get('duration')) or segment['duration'] < 0):
                        raise ValueError('Transcript contains invalid segments.')
                transcription = data.get('transcription', {})
                if not isinstance(transcription, dict):
                    raise ValueError('Transcription must be a JSON object.')
                model = transcription.get('model', 'whisper')
                stem = re.sub(r'[^A-Za-z0-9._-]+', '-', str(data.get('source_name', 'input'))).strip('.-')[:100] or 'input'
                data.pop('source_name', None)
                destination = output_dir / f'{stem}.transcript.json'
                temporary = destination.with_suffix(destination.suffix + '.tmp')
                temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
                temporary.replace(destination)
                saved.set()
                body = json.dumps({'saved': str(destination), 'segments': len(segments), 'model': model}).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                # Give the browser time to receive its success response.
                threading.Timer(1.0, self.server.shutdown).start()
            except (ValueError, TypeError, json.JSONDecodeError) as error:
                self.send_error(400, str(error))

    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        print(f'Local transcription page: http://{args.host}:{server.server_port}/browser-transcribe.html', flush=True)
        timeout = threading.Timer(30 * 60, server.shutdown)
        timeout.daemon = True
        timeout.start()
        try:
            server.serve_forever()
        finally:
            timeout.cancel()
    if not saved.is_set():
        print('The local transcription session ended without saving a transcript.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
