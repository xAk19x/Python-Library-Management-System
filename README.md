# Python-Library-Management-System

A desktop and console library management system written entirely in Python.

The project does not use another programming language, SQL, external packages, or a database server. It uses Python's built-in Tkinter interface and stores books, students, and loan records in `library_data.json`.

## Features

- Desktop dashboard with collection, student, active-loan, and overdue summaries
- Minimalist cream, charcoal, and muted-gold desktop styling
- Searchable book, student, and loan lists
- Add, modify, and delete student records
- Add, modify, and delete book records
- Issue and return books with a configurable loan period
- Track due dates and highlight overdue loans
- Track available copies and active loans
- Preserve loan history
- Prevent invalid edits and deletions
- Automatically save data atomically to JSON
- Export books, students, or loan history to CSV
- Create JSON data backups

## Run the desktop app

```text
python library_gui.py
```

The desktop app uses Tkinter, which is included with most standard Python installations. A `library_data.json` file is created automatically when the first record is saved.

## Run the console app

```text
python library.py
```

Both interfaces use the same JSON file, so data entered in either interface is available in the other.

## Tests

```text
python -m unittest
```

## Improvements

The implementation also improves the original project by:

- Removing MySQL and hardcoded database passwords
- Tracking every loan, including issue and return timestamps
- Supporting multiple copies of the same book
- Preventing duplicate IDs and double issuance of the same copy
- Preventing deletion of records with active loans
- Validating numeric input
- Using atomic JSON file writes to avoid corrupted data
