import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from fetch_transcript import _parse_transcript_xml, fetch_transcript_api


class CaptionTimingTests(unittest.TestCase):
    def test_xml_preserves_millisecond_precision(self):
        for xml in (
            '<timedtext><body><p t="15" d="40">Short cue</p></body></timedtext>',
            '<transcript><text start="0.015" dur="0.04">Short cue</text></transcript>',
        ):
            with self.subTest(xml=xml):
                self.assertEqual(_parse_transcript_xml(xml), [
                    {'start': 0.015, 'duration': 0.04, 'text': 'Short cue'},
                ])

    def test_optional_transcript_client_preserves_precision(self):
        cue = SimpleNamespace(start=0.015, duration=0.04, text='Short cue')
        api = Mock(return_value=Mock(fetch=Mock(return_value=[cue])))
        client = SimpleNamespace(YouTubeTranscriptApi=api)
        with patch.dict(sys.modules, {'youtube_transcript_api': client}):
            self.assertEqual(fetch_transcript_api('J5n2aS37rpE', 'en'), [
                {'start': 0.015, 'duration': 0.04, 'text': 'Short cue'},
            ])
