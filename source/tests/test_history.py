import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from openpyxl import load_workbook
from history import ExcelHistory

TEMPLATE = Path(__file__).resolve().parents[1] / 'hydration_history_template.xlsx'

class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.history = ExcelHistory(TEMPLATE, self.temp.name)

    def complete(self):
        return self.history.append_completed(45, 10, 'top', 2)

    def test_append_and_summary(self):
        self.assertTrue(self.complete())
        stats = self.history.stats()
        self.assertEqual(stats['today'], 1)
        self.assertEqual(stats['pending'], 0)
        wb = load_workbook(self.history.path)
        self.addCleanup(wb.close)
        self.assertEqual(wb['Hydration Log'].cell(3, 5).value, 10)
        self.assertEqual(wb['Hydration Log'].cell(3, 7).value, 3)
        self.assertEqual(wb['Daily Summary'].cell(3, 2).value, 1)
        self.assertTrue(wb['Hydration Log'].column_dimensions['I'].hidden)

    def test_locked_excel_recovers_after_restart(self):
        real_replace = os.replace
        def locked(src, dst):
            if Path(dst) == self.history.path:
                raise PermissionError('Excel is open')
            return real_replace(src, dst)
        with patch('history.os.replace', side_effect=locked):
            self.assertFalse(self.complete())
            self.assertEqual(self.history.stats()['today'], 1)
            self.assertEqual(self.history.stats()['pending'], 1)
        restarted = ExcelHistory(TEMPLATE, self.temp.name)
        self.assertTrue(restarted.flush_pending())
        self.assertTrue(restarted.flush_pending())
        self.assertEqual(restarted.stats()['today'], 1)
        self.assertEqual(restarted.stats()['pending'], 0)

    def test_crash_after_excel_commit_does_not_duplicate(self):
        real_write = self.history._write_pending
        def crash_on_clear(events):
            if not events:
                raise OSError('simulated crash after Excel saved')
            real_write(events)
        with patch.object(self.history, '_write_pending', side_effect=crash_on_clear):
            self.assertFalse(self.complete())
        self.assertEqual(self.history.stats()['today'], 1)
        self.assertTrue(self.history.flush_pending())
        self.assertEqual(self.history.stats()['today'], 1)

    def test_many_pending_completions(self):
        with patch.object(self.history, 'flush_pending', return_value=False):
            for _ in range(3):
                self.assertFalse(self.complete())
        self.assertEqual(self.history.stats()['today'], 3)
        self.assertTrue(self.history.flush_pending())
        self.assertEqual(self.history.stats()['today'], 3)

    def test_failed_journal_does_not_claim_success(self):
        with patch.object(self.history, '_write_pending', side_effect=PermissionError('disk denied')):
            with self.assertRaises(PermissionError):
                self.complete()
        self.assertEqual(self.history.stats()['today'], 0)

    def test_existing_eight_column_workbook_is_preserved(self):
        from datetime import date
        wb = load_workbook(self.history.path)
        wb['Hydration Log'].append([date.today(), '09:00', 1, 30, 0, 'middle', 1, 'my note'])
        wb.save(self.history.path)
        wb.close()
        self.assertTrue(self.complete())
        self.assertEqual(self.history.stats()['today'], 2)
        wb = load_workbook(self.history.path)
        self.addCleanup(wb.close)
        self.assertEqual(wb['Hydration Log'].cell(3, 8).value, 'my note')

    def test_corrupt_pending_journal_is_not_discarded(self):
        self.history.pending_path.write_text('broken journal')
        with self.assertRaises(json.JSONDecodeError):
            self.complete()
        self.assertEqual(self.history.pending_path.read_text(), 'broken journal')

    def csv_rows(self, path):
        import csv
        with path.open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.DictReader(stream))

    def test_csv_completion_and_summary(self):
        self.assertTrue(self.complete())
        rows = self.csv_rows(self.history.csv_path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['Snooze Used (min)'], '10')
        self.assertEqual(rows[0]['Flight Pattern'], '3')
        summary = self.csv_rows(self.history.summary_csv_path)
        self.assertEqual(summary[0]['Completed Reminders'], '1')

    def test_csv_backfills_existing_workbook(self):
        self.assertTrue(self.complete())
        self.history.csv_path.unlink()
        self.history.summary_csv_path.unlink()
        restarted = ExcelHistory(TEMPLATE, self.temp.name)
        self.assertTrue(restarted.flush_pending())
        self.assertEqual(len(self.csv_rows(restarted.csv_path)), 1)

    def test_csv_includes_pending_while_workbook_locked(self):
        real_replace = os.replace
        def locked(src, dst):
            if Path(dst) == self.history.path:
                raise PermissionError('Excel is open')
            return real_replace(src, dst)
        with patch('history.os.replace', side_effect=locked):
            self.assertFalse(self.complete())
            self.assertEqual(len(self.csv_rows(self.history.csv_path)), 1)
        self.assertTrue(self.history.flush_pending())
        self.assertEqual(len(self.csv_rows(self.history.csv_path)), 1)

    def test_csv_lock_retries_without_losing_completion(self):
        real_replace = os.replace
        def locked(src, dst):
            if Path(dst) == self.history.csv_path:
                raise PermissionError('CSV is locked')
            return real_replace(src, dst)
        with patch('history.os.replace', side_effect=locked):
            self.assertTrue(self.complete())
            self.assertTrue(self.history.last_csv_error)
        self.assertTrue(self.history.flush_pending())
        self.assertEqual(self.history.last_csv_error, '')
        self.assertEqual(len(self.csv_rows(self.history.csv_path)), 1)

    def test_csv_quotes_notes_and_neutralizes_formulas(self):
        self.assertTrue(self.complete())
        wb = load_workbook(self.history.path)
        wb['Hydration Log'].cell(3, 8, 'text, with "quotes" and\na newline')
        wb.save(self.history.path)
        wb.close()
        self.history.export_csv(force=True)
        self.assertEqual(self.csv_rows(self.history.csv_path)[0]['Notes'],
                         'text, with "quotes" and\na newline')
        self.assertEqual(self.history._csv_value('=1+1'), "'=1+1")

if __name__ == '__main__':
    unittest.main()
