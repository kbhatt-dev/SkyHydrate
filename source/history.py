"""Local Excel history with an atomic, retryable pending-completion journal."""
import csv
import json
import os
import shutil
import uuid
from pathlib import Path
from datetime import datetime, date, timedelta
from openpyxl import load_workbook


class ExcelHistory:
    def __init__(self, template_path, data_dir):
        self.template_path = Path(template_path)
        self.path = Path(data_dir) / 'SkyHydrate_Hydration_History.xlsx'
        self.pending_path = self.path.with_suffix('.pending.json')
        self.last_error = ''
        self.last_csv_error = ''
        self.csv_path = self.path.with_suffix('.csv')
        self.summary_csv_path = self.path.with_name('SkyHydrate_Daily_Summary.csv')
        self._csv_signature = None
        self.ensure_file()

    def ensure_file(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            shutil.copy2(self.template_path, self.path)

    def _pending(self):
        if not self.pending_path.exists():
            return []
        # Never discard an unreadable journal silently.
        return json.loads(self.pending_path.read_text(encoding='utf-8'))

    def _write_pending(self, events):
        temp = self.pending_path.with_suffix('.tmp')
        with temp.open('w', encoding='utf-8') as stream:
            json.dump(events, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, self.pending_path)

    def append_completed(self, interval, snooze_used, position, pattern):
        events = self._pending()
        events.append(dict(id=uuid.uuid4().hex, at=datetime.now().isoformat(),
                           interval=interval, snooze=snooze_used,
                           position=position, pattern=pattern + 1))
        self._write_pending(events)  # Commit before trying Excel (which may be locked).
        return self.flush_pending()

    def flush_pending(self):
        synced = self._flush_workbook()
        try:
            self.export_csv()
        except Exception as exc:
            # The completion remains in the workbook/journal; retry exports next tick.
            self.last_csv_error = str(exc)
        return synced

    def _flush_workbook(self):
        events = self._pending()
        if not events:
            self.last_error = ''
            return True
        wb = None
        temp = self.path.with_name(self.path.stem + '.writing.xlsx')
        try:
            self.ensure_file()
            wb = load_workbook(self.path)
            log = wb['Hydration Log']
            log.cell(2, 9, 'Event ID')
            log.column_dimensions['I'].hidden = True
            known = {row[8] for row in log.iter_rows(min_row=3, max_col=9, values_only=True) if row[8]}
            for event in events:
                if event['id'] in known:
                    continue
                stamp = datetime.fromisoformat(event['at'])
                log.append([stamp.date(), stamp.time().replace(microsecond=0), 1,
                            event['interval'], event['snooze'], event['position'],
                            event['pattern'], '', event['id']])
                log.cell(log.max_row, 1).number_format = 'yyyy-mm-dd'
                log.cell(log.max_row, 2).number_format = 'hh:mm AM/PM'
                known.add(event['id'])
            self._refresh_daily_summary(wb)
            wb.save(temp)
            wb.close()
            wb = None
            os.replace(temp, self.path)
            self._write_pending([])
            self.last_error = ''
            return True
        except Exception as exc:
            self.last_error = str(exc)
            return False
        finally:
            if wb is not None:
                wb.close()
            if temp.exists():
                temp.unlink()

    @staticmethod
    def _counts(rows):
        counts = {}
        for row in rows:
            d, completed = row[0], row[2]
            if isinstance(d, datetime):
                d = d.date()
            if d and completed:
                counts[d] = counts.get(d, 0) + int(completed)
        return counts

    @staticmethod
    def _streak_dates(counts):
        cursor = date.today()
        if not counts.get(cursor):
            cursor -= timedelta(days=1)
        result = set()
        while counts.get(cursor, 0):
            result.add(cursor)
            cursor -= timedelta(days=1)
        return result

    def _refresh_daily_summary(self, wb):
        counts = self._counts(wb['Hydration Log'].iter_rows(min_row=3, values_only=True))
        summary = wb['Daily Summary']
        if summary.max_row > 2:
            summary.delete_rows(3, summary.max_row - 2)
        streak = self._streak_dates(counts)
        for d in sorted(counts):
            summary.append([d, counts[d], counts[d], 'Current streak' if d in streak else ''])
            summary.cell(summary.max_row, 1).number_format = 'yyyy-mm-dd'

    def _all_rows(self):
        self.ensure_file()
        wb = load_workbook(self.path, read_only=True, data_only=True)
        try:
            rows = list(wb['Hydration Log'].iter_rows(min_row=3, max_col=9, values_only=True))
        finally:
            wb.close()
        known = {r[8] for r in rows if r[8]}
        pending = self._pending()
        for event in pending:
            if event['id'] not in known:
                stamp = datetime.fromisoformat(event['at'])
                rows.append((stamp.date(), stamp.time().replace(microsecond=0), 1, event['interval'], event['snooze'],
                             event['position'], event['pattern'], '', event['id']))
        return rows, sum(e['id'] not in known for e in pending)

    def stats(self):
        rows, pending_count = self._all_rows()
        counts = self._counts(rows)
        recent = [(r[0].date() if isinstance(r[0], datetime) else r[0], r[1], r[3], r[5], r[6])
                  for r in rows if r[0] and r[2]]
        return dict(today=counts.get(date.today(), 0), streak=len(self._streak_dates(counts)),
                    recent=list(reversed(recent[-10:])), path=self.path,
                    pending=pending_count, csv_path=self.csv_path, csv_error=self.last_csv_error)

    @staticmethod
    def _csv_value(value):
        if value is None:
            return ''
        if isinstance(value, datetime):
            return value.date().isoformat()
        if hasattr(value, 'isoformat'):
            return value.isoformat()
        # Treat text as text when opened in spreadsheet software.
        if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
            return "'" + value
        return value

    def _write_csv(self, path, header, rows):
        temp = path.with_suffix('.csv.tmp')
        try:
            with temp.open('w', encoding='utf-8-sig', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(header)
                writer.writerows([[self._csv_value(v) for v in row] for row in rows])
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, path)
        finally:
            if temp.exists():
                temp.unlink()

    def export_csv(self, force=False):
        """Export old and new completions, including durable but unsynced events."""
        def stamp(path):
            return (path.stat().st_mtime_ns, path.stat().st_size) if path.exists() else None
        signature = (stamp(self.path), stamp(self.pending_path), date.today())
        if (not force and signature == self._csv_signature
                and self.csv_path.exists() and self.summary_csv_path.exists()):
            return self.csv_path
        rows, _ = self._all_rows()
        rows = [row for row in rows if row[0] and row[2]]
        self._write_csv(self.csv_path,
            ['Date', 'Time', 'Completed', 'Reminder Interval (min)', 'Snooze Used (min)',
             'Position', 'Flight Pattern', 'Notes'],
            [row[:8] for row in rows])
        counts = self._counts(rows)
        streak = self._streak_dates(counts)
        self._write_csv(self.summary_csv_path,
            ['Date', 'Completed Reminders', 'Daily Total', 'Streak Status'],
            [[d, counts[d], counts[d], 'Current streak' if d in streak else ''] for d in sorted(counts)])
        self._csv_signature = signature
        self.last_csv_error = ''
        return self.csv_path
