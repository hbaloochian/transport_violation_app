import tempfile
import unittest
from pathlib import Path
from app.services.database import Database

class DatabaseTests(unittest.TestCase):
    def test_save_and_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "test.sqlite3"))
            row_id = db.save_violation({
                "created_at":"2026-12-01T00:00:00+00:00", "inquiry_type":"cargo",
                "plate":"۱۲ب۳۴۵۶۷", "violation_type":"اضافه‌بار",
                "officer_report":"آزمایش"
            })
            self.assertEqual(row_id, 1)
            rows = db.list_violations()
            self.assertEqual(rows[0]["plate"], "۱۲ب۳۴۵۶۷")
            self.assertEqual(rows[0]["status"], "pending")

    def test_settings_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "test.sqlite3"))
            db.set_setting("auto_inquiry", True)
            self.assertTrue(db.get_setting("auto_inquiry"))

if __name__ == "__main__":
    unittest.main()
