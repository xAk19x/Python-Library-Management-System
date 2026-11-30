import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from library import Library


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = Path(self.temp_dir.name) / "library.json"
        self.library = Library(self.data_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_issue_and_return_updates_copies_and_loans(self):
        self.library.data["students"] = {
            "101": {"name": "Asha", "class_and_section": "12-A"}
        }
        self.library.data["books"] = {
            "10": {
                "title": "Python Basics",
                "author": "Test Author",
                "genre": "Education",
                "total_copies": 2,
                "available_copies": 2,
            }
        }

        with patch("builtins.input", side_effect=["101", "10"]):
            self.library.issue_book()

        self.assertEqual(self.library.data["books"]["10"]["available_copies"], 1)
        self.assertEqual(len(self.library.data["loans"]), 1)
        self.assertIsNone(self.library.data["loans"][0]["returned_at"])
        self.assertEqual(
            self.library.data["loans"][0]["due_at"],
            (date.today() + timedelta(days=14)).isoformat(),
        )

        with patch("builtins.input", side_effect=["101", "10"]):
            self.library.return_book()

        self.library.save()
        reloaded = Library(self.data_file)
        self.assertEqual(reloaded.data["books"]["10"]["available_copies"], 2)
        self.assertIsNotNone(reloaded.data["loans"][0]["returned_at"])

    def test_issue_prevents_double_loan_of_same_book(self):
        self.library.data["students"] = {
            "101": {"name": "Asha", "class_and_section": "12-A"}
        }
        self.library.data["books"] = {
            "10": {
                "title": "Python Basics",
                "author": "Test Author",
                "genre": "Education",
                "total_copies": 2,
                "available_copies": 2,
            }
        }

        with patch("builtins.input", side_effect=["101", "10"]):
            self.library.issue_book()
        with patch("builtins.input", side_effect=["101", "10"]):
            self.library.issue_book()

        self.assertEqual(self.library.data["books"]["10"]["available_copies"], 1)
        self.assertEqual(len(self.library.data["loans"]), 1)

    def test_modify_book_rejects_zero_total_copies(self):
        self.library.data["books"] = {
            "10": {
                "title": "Python Basics",
                "author": "Test Author",
                "genre": "Education",
                "total_copies": 2,
                "available_copies": 2,
            }
        }

        with patch("builtins.input", side_effect=["10", "", "", "", "0"]):
            self.library.modify_book()

        book = self.library.data["books"]["10"]
        self.assertEqual(book["total_copies"], 2)
        self.assertEqual(book["available_copies"], 2)


if __name__ == "__main__":
    unittest.main()
