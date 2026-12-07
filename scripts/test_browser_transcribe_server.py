from contextlib import redirect_stderr, redirect_stdout
import http.client
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

import browser_transcribe_server

SERVER = Path(__file__).with_name('browser_transcribe_server.py')


class BrowserTranscriptTests(unittest.TestCase):
    def test_invalid_objects_do_not_interrupt_a_later_valid_save(self):
        with TemporaryDirectory() as directory, subprocess.Popen(
            [sys.executable, str(SERVER), '--port', '0', '--output-dir', directory],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as server:
            try:
                url = server.stdout.readline().strip().removeprefix('Local transcription page: ')
                port = urlsplit(url).port
                self.assertGreater(port, 0)
                segments = [{'start': 0, 'duration': 1, 'text': 'hello'}]
                for data in ([], {'segments': segments, 'transcription': None}):
                    with self.subTest(data=data):
                        status, _ = self.save(port, data)
                        self.assertEqual(status, 400)
                        self.assertFalse(list(Path(directory).iterdir()))
                status, response = self.save(port, {'segments': segments, 'source_name': 'sample'})
                self.assertEqual(status, 200)
                saved = Path(json.loads(response)['saved'])
                self.assertEqual(json.loads(saved.read_text(encoding='utf-8'))['segments'], segments)
                self.assertEqual(server.wait(timeout=8), 0)
            finally:
                if server.poll() is None:
                    server.kill()
                server.communicate(timeout=5)

    def test_idle_timeout_reports_that_no_transcript_was_saved(self):
        make_timer = threading.Timer
        with TemporaryDirectory() as directory:
            arguments = [str(SERVER), '--port', '0', '--output-dir', directory]
            with patch.object(sys, 'argv', arguments), patch.object(
                threading, 'Timer', side_effect=lambda seconds, callback: make_timer(0.05, callback)
            ), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(browser_transcribe_server.main(), 1)
            self.assertIn('without saving a transcript', errors.getvalue())
            self.assertFalse(list(Path(directory).iterdir()))

    def save(self, port, data):
        connection = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        try:
            connection.request('POST', '/save-transcript', json.dumps(data))
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()
