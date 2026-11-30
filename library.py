import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


DATA_FILE = Path(__file__).with_name("library_data.json")


class Library:
    def __init__(self, data_file=DATA_FILE):
        self.data_file = Path(data_file)
        self.data = self.load()

    def load(self):
        if not self.data_file.exists():
            return {"books": {}, "students": {}, "loans": []}

        try:
            with self.data_file.open("r", encoding="utf-8") as file:
                data = json.load(file)
            if not all(key in data for key in ("books", "students", "loans")):
                raise ValueError("Invalid data structure")
            return data
        except (json.JSONDecodeError, OSError, ValueError) as error:
            raise RuntimeError(f"Could not load library data: {error}")

    def save(self):
        temporary_file = self.data_file.with_suffix(".tmp")
        try:
            with temporary_file.open("w", encoding="utf-8") as file:
                json.dump(self.data, file, indent=2, ensure_ascii=False)
            temporary_file.replace(self.data_file)
        except OSError as error:
            raise RuntimeError(f"Could not save library data: {error}")

    @staticmethod
    def ask_int(prompt, minimum=1):
        try:
            value = int(input(prompt).strip())
            if value < minimum:
                raise ValueError
            return value
        except ValueError:
            print(f"Please enter a whole number greater than or equal to {minimum}.")
            return None

    def add_student(self):
        admission_number = self.ask_int("Admission number: ")
        if admission_number is None:
            return

        key = str(admission_number)
        if key in self.data["students"]:
            print("A student with that admission number already exists.")
            return

        name = input("Student name: ").strip()
        class_section = input("Class and section: ").strip()
        if not name or not class_section:
            print("Name and class/section cannot be empty.")
            return

        self.data["students"][key] = {
            "name": name,
            "class_and_section": class_section,
        }
        self.save()
        print("Student added successfully.")

    def add_book(self):
        book_id = self.ask_int("Book ID: ")
        copies = self.ask_int("Number of copies: ")
        if book_id is None or copies is None:
            return

        key = str(book_id)
        if key in self.data["books"]:
            print("A book with that ID already exists.")
            return

        title = input("Title: ").strip()
        author = input("Author: ").strip()
        genre = input("Genre: ").strip()
        if not title or not author:
            print("Title and author cannot be empty.")
            return

        self.data["books"][key] = {
            "title": title,
            "author": author,
            "genre": genre,
            "total_copies": copies,
            "available_copies": copies,
        }
        self.save()
        print("Book added successfully.")

    def delete_student(self):
        admission_number = self.ask_int("Admission number to delete: ")
        if admission_number is None:
            return

        key = str(admission_number)
        active_loans = [loan for loan in self.data["loans"] if loan["admission_number"] == key and loan["returned_at"] is None]
        if active_loans:
            print("Cannot delete a student with active loans. Return the books first.")
            return

        if self.data["students"].pop(key, None) is None:
            print("Student not found.")
            return

        self.save()
        print("Student deleted successfully.")

    def delete_book(self):
        book_id = self.ask_int("Book ID to delete: ")
        if book_id is None:
            return

        key = str(book_id)
        active_loans = [loan for loan in self.data["loans"] if loan["book_id"] == key and loan["returned_at"] is None]
        if active_loans:
            print("Cannot delete a book while copies are issued.")
            return

        if self.data["books"].pop(key, None) is None:
            print("Book not found.")
            return

        self.save()
        print("Book deleted successfully.")

    def modify_student(self):
        admission_number = self.ask_int("Admission number to modify: ")
        if admission_number is None:
            return

        key = str(admission_number)
        student = self.data["students"].get(key)
        if student is None:
            print("Student not found.")
            return

        print("Leave a field blank to keep its current value.")
        name = input(f"Name [{student['name']}]: ").strip()
        class_section = input(f"Class/section [{student['class_and_section']}]: ").strip()
        if name:
            student["name"] = name
        if class_section:
            student["class_and_section"] = class_section

        self.save()
        print("Student updated successfully.")

    def modify_book(self):
        book_id = self.ask_int("Book ID to modify: ")
        if book_id is None:
            return

        key = str(book_id)
        book = self.data["books"].get(key)
        if book is None:
            print("Book not found.")
            return

        print("Leave a field blank to keep its current value.")
        title = input(f"Title [{book['title']}]: ").strip()
        author = input(f"Author [{book['author']}]: ").strip()
        genre = input(f"Genre [{book['genre']}]: ").strip()
        copy_input = input(f"Total copies [{book['total_copies']}]: ").strip()

        if title:
            book["title"] = title
        if author:
            book["author"] = author
        if genre:
            book["genre"] = genre
        if copy_input:
            try:
                new_total = int(copy_input)
            except ValueError:
                print("Invalid copy count; no changes were saved.")
                return

            if new_total < 1:
                print("The total number of copies must be at least 1.")
                return

            issued = book["total_copies"] - book["available_copies"]
            if new_total < issued:
                print("The total cannot be lower than the number of currently issued copies.")
                return
            book["total_copies"] = new_total
            book["available_copies"] = new_total - issued

        self.save()
        print("Book updated successfully.")

    def issue_book(self):
        admission_number = self.ask_int("Admission number: ")
        book_id = self.ask_int("Book ID: ")
        if admission_number is None or book_id is None:
            return

        student_key = str(admission_number)
        book_key = str(book_id)
        if student_key not in self.data["students"]:
            print("Student not found.")
            return

        book = self.data["books"].get(book_key)
        if book is None:
            print("Book not found.")
            return

        if book["available_copies"] <= 0:
            print("No copies of this book are currently available.")
            return

        already_loaned = any(
            loan["admission_number"] == student_key
            and loan["book_id"] == book_key
            and loan["returned_at"] is None
            for loan in self.data["loans"]
        )
        if already_loaned:
            print("This student already has an active copy of this book.")
            return

        now = datetime.now(timezone.utc).isoformat()
        self.data["loans"].append({
            "book_id": book_key,
            "admission_number": student_key,
            "issued_at": now,
            "due_at": (date.today() + timedelta(days=14)).isoformat(),
            "returned_at": None,
        })
        book["available_copies"] -= 1
        self.save()
        print("Book issued successfully.")

    def return_book(self):
        admission_number = self.ask_int("Admission number: ")
        book_id = self.ask_int("Book ID: ")
        if admission_number is None or book_id is None:
            return

        student_key = str(admission_number)
        book_key = str(book_id)
        for loan in reversed(self.data["loans"]):
            if (
                loan["admission_number"] == student_key
                and loan["book_id"] == book_key
                and loan["returned_at"] is None
            ):
                loan["returned_at"] = datetime.now(timezone.utc).isoformat()
                book = self.data["books"].get(book_key)
                if book:
                    book["available_copies"] = min(
                        book["total_copies"],
                        book["available_copies"] + 1,
                    )
                self.save()
                print("Book returned successfully.")
                return

        print("No matching active loan was found.")

    def display_books(self):
        if not self.data["books"]:
            print("No books found.")
            return

        print("\nBOOKS")
        print("-" * 70)
        for book_id, book in sorted(self.data["books"].items(), key=lambda item: int(item[0])):
            print(
                f"ID: {book_id} | {book['title']} | Author: {book['author']} | "
                f"Genre: {book['genre']} | Available: {book['available_copies']}/{book['total_copies']}"
            )

    def display_students(self):
        if not self.data["students"]:
            print("No students found.")
            return

        print("\nSTUDENTS")
        print("-" * 70)
        for admission_number, student in sorted(self.data["students"].items(), key=lambda item: int(item[0])):
            print(
                f"Admission: {admission_number} | {student['name']} | "
                f"Class: {student['class_and_section']}"
            )

    def display_loans(self):
        active_loans = [loan for loan in self.data["loans"] if loan["returned_at"] is None]
        if not active_loans:
            print("No active loans.")
            return

        print("\nACTIVE LOANS")
        print("-" * 70)
        for loan in active_loans:
            book = self.data["books"].get(loan["book_id"])
            student = self.data["students"].get(loan["admission_number"])
            book_name = book["title"] if book else "Unknown book"
            student_name = student["name"] if student else "Unknown student"
            print(
                f"{student_name} ({loan['admission_number']}) borrowed "
                f"{book_name} ({loan['book_id']}) on {loan['issued_at']} "
                f"| Due: {loan.get('due_at', 'Not set')}"
            )


def print_menu():
    print("\n|| PYTHON LIBRARY MANAGEMENT SYSTEM ||")
    print("1.  Add student")
    print("2.  Add book")
    print("3.  Modify student")
    print("4.  Modify book")
    print("5.  Delete student")
    print("6.  Delete book")
    print("7.  Issue book")
    print("8.  Return book")
    print("9.  Display books")
    print("10. Display students")
    print("11. Display active loans")
    print("12. Exit")


def main():
    try:
        library = Library()
    except RuntimeError as error:
        print(error)
        return

    actions = {
        "1": library.add_student,
        "2": library.add_book,
        "3": library.modify_student,
        "4": library.modify_book,
        "5": library.delete_student,
        "6": library.delete_book,
        "7": library.issue_book,
        "8": library.return_book,
        "9": library.display_books,
        "10": library.display_students,
        "11": library.display_loans,
    }

    while True:
        print_menu()
        choice = input("Choose an option: ").strip()
        if choice == "12":
            print("Exiting the system.")
            break

        action = actions.get(choice)
        if action:
            try:
                action()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting the system.")
                break
        else:
            print("Invalid option. Choose a number from 1 to 12.")


if __name__ == "__main__":
    main()
