from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Lock
import unittest
from unittest.mock import patch

from digest import write


class CacheWriteTests(unittest.TestCase):
    def test_concurrent_writes_use_independent_temporary_files(self):
        with TemporaryDirectory() as directory:
            destination = Path(directory) / 'current.json'
            path_type = type(destination)
            replace = path_type.replace
            both_written = Barrier(2)
            rename_lock = Lock()

            def synchronized_replace(temp, target):
                both_written.wait(timeout=5)
                with rename_lock:
                    return replace(temp, target)

            records = [{'attempt': 'first'}, {'attempt': 'second'}]
            with patch.object(path_type, 'replace', synchronized_replace), ThreadPoolExecutor(2) as pool:
                pending = [pool.submit(write, destination, record) for record in records]
                for future in pending:
                    future.result(timeout=10)

            self.assertIn(json.loads(destination.read_text(encoding='utf-8')), records)
            self.assertEqual(list(destination.parent.iterdir()), [destination])
