import importlib.util
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'codex_skill_stats.py'
spec = importlib.util.spec_from_file_location('codex_skill_stats', SCRIPT)
stats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stats)


def message(day, name):
    return {'timestamp': day + 'T00:00:00Z', 'type': 'response_item', 'payload': {'type': 'message', 'role': 'user', 'content': [{'type': 'input_text', 'text': f'<skill>\n<name>{name}</name>\n<path>/fixture/SKILL.md</path>\n</skill>'}]}}


class CodexStatsTest(unittest.TestCase):
    def test_sessions_deduplicate_per_turn_and_filter_period(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            active, archived = root / 'sessions', root / 'archived_sessions'
            active.mkdir()
            archived.mkdir()
            rows = [
                {'type': 'event_msg', 'payload': {'type': 'task_started'}},
                message('2026-11-01', 'sample:alpha'),
                message('2026-11-01', 'sample:alpha'),
                message('2026-11-01', 'sample:beta'),
                {'type': 'event_msg', 'payload': {'type': 'task_started'}},
                message('2026-12-01', 'sample:alpha'),
                {'timestamp': '2026-12-01T00:00:00Z', 'type': 'response_item', 'payload': {'type': 'message', 'role': 'developer', 'content': [{'type': 'input_text', 'text': '<skill><name>ignored</name></skill>'}]}},
            ]
            (active / 'one.jsonl').write_text('\n'.join(map(json.dumps, rows)) + '\n', encoding='utf-8')
            (archived / 'two.jsonl').write_text(json.dumps(message('2026-12-02', 'sample:alpha')) + '\n{bad json\n', encoding='utf-8')
            counts, last, files, errors = stats.collect([active, archived])
            self.assertEqual(counts, {'sample:alpha': 3, 'sample:beta': 1})
            self.assertEqual(last['sample:alpha'], '2026-12-02')
            self.assertEqual((files, errors), (2, 1))
            counts, _, _, _ = stats.collect([active, archived], date(2026, 12, 1), date(2027, 1, 1))
            self.assertEqual(counts, {'sample:alpha': 2})

    def test_period_validation(self):
        self.assertEqual(stats.period_bounds('2026-12'), (date(2026, 12, 1), date(2027, 1, 1)))
        self.assertEqual(stats.period_bounds('2026-04-01'), (date(2026, 4, 1), None))
        with self.assertRaises(ValueError):
            stats.period_bounds('2026-13')


if __name__ == '__main__':
    unittest.main()
