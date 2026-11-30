import csv
import json
import tkinter as tk
from datetime import date, datetime, timedelta, timezone
from tkinter import filedialog, messagebox, ttk

from library import Library


BG = "#f5f2ea"
PANEL = "#fffefa"
INK = "#292a25"
MUTED = "#827f75"
ACCENT = "#9a8059"
SIDEBAR = "#242722"
GREEN = "#64775d"
RED = "#a45e52"


def readable_date(value):
    if not value:
        return "—"
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return str(value)


class LibraryApp:
    def __init__(self, root, library=None):
        self.root = root
        self.library = library or Library()
        self.page = "Dashboard"
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh_table())
        self.tree = None
        self.table_kind = None

        self.root.title("The Library | Collection Manager")
        self.root.geometry("1180x760")
        self.root.minsize(940, 620)
        self.root.configure(bg=BG)
        self._configure_style()
        self._build_shell()
        self.show_page("Dashboard")

    def _configure_style(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                        foreground=INK, rowheight=38, borderwidth=0,
                        font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background="#f1ede4", foreground=MUTED,
                        font=("Segoe UI Semibold", 9), relief="flat", padding=10)
        style.map("Treeview", background=[("selected", "#eee6d8")],
                  foreground=[("selected", INK)])
        style.configure("TCombobox", padding=7, fieldbackground="#f8f6f0")

    def _build_shell(self):
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)
        sidebar = tk.Frame(shell, bg=SIDEBAR, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=22, pady=(30, 42))
        tk.Label(brand, text="L", bg=ACCENT, fg="white",
                 font=("Georgia", 16), width=2, height=1).pack(side="left")
        brand_text = tk.Frame(brand, bg=SIDEBAR)
        brand_text.pack(side="left", padx=10)
        tk.Label(brand_text, text="THE LIBRARY", bg=SIDEBAR, fg="#f4f0e8",
                 font=("Georgia", 11)).pack(anchor="w")
        tk.Label(brand_text, text="COLLECTION MANAGER", bg=SIDEBAR, fg="#aaa89d",
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))

        tk.Label(sidebar, text="MENU", bg=SIDEBAR, fg="#8f9086",
                 font=("Segoe UI Semibold", 8)).pack(anchor="w", padx=22, pady=(0, 12))
        self.nav_buttons = {}
        for page in ("Dashboard", "Books", "Students", "Loans"):
            button = tk.Button(
                sidebar, text=f"  {page}", anchor="w", relief="flat",
                borderwidth=0, padx=14, pady=11, cursor="hand2",
                font=("Segoe UI", 10), command=lambda selected=page: self.show_page(selected),
            )
            button.pack(fill="x", padx=12, pady=2)
            self.nav_buttons[page] = button

        tk.Label(sidebar, text="PYTHON  ·  JSON STORAGE", bg=SIDEBAR, fg="#8f9086",
                 font=("Segoe UI", 8)).pack(side="bottom", anchor="w", padx=22, pady=20)

        self.content = tk.Frame(shell, bg=BG)
        self.content.pack(side="left", fill="both", expand=True)
        header = tk.Frame(self.content, bg=PANEL, height=76)
        header.pack(fill="x")
        header.pack_propagate(False)
        self.page_title = tk.Label(header, text="", bg=PANEL, fg=INK,
                                   font=("Georgia", 16))
        self.page_title.pack(side="left", padx=32)
        actions = tk.Frame(header, bg=PANEL)
        actions.pack(side="right", padx=28)
        self._button(actions, "Export CSV", self.export_csv, subtle=True).pack(side="left", padx=5)
        self._button(actions, "Backup data", self.backup_data, subtle=True).pack(side="left", padx=5)
        self.body = tk.Frame(self.content, bg=BG)
        self.body.pack(fill="both", expand=True, padx=32, pady=28)

    def _button(self, parent, text, command, subtle=False, danger=False):
        background = RED if danger else ("#f1ede4" if subtle else ACCENT)
        foreground = "white" if danger or not subtle else INK
        return tk.Button(
            parent, text=text, command=command, bg=background, fg=foreground,
            activebackground=background, activeforeground=foreground,
            relief="flat", borderwidth=0, padx=14, pady=9, cursor="hand2",
            font=("Segoe UI Semibold", 9),
        )

    def show_page(self, page):
        self.page = page
        self.table_kind = None
        self.tree = None
        self.search_var.set("")
        self.page_title.configure(text=page)
        for name, button in self.nav_buttons.items():
            active = name == page
            button.configure(bg="#393b34" if active else SIDEBAR,
                             fg="#f4f0e8" if active else "#b8b6aa",
                             activebackground="#393b34")
        for child in self.body.winfo_children():
            child.destroy()

        if page == "Dashboard":
            self._dashboard()
        else:
            self._records_page(page)

    def _panel(self, parent, **kwargs):
        return tk.Frame(parent, bg=PANEL, highlightthickness=1,
                        highlightbackground="#e7e1d6", **kwargs)

    def _dashboard(self):
        today = date.today()
        books = self.library.data["books"]
        students = self.library.data["students"]
        loans = self.library.data["loans"]
        active = [loan for loan in loans if loan.get("returned_at") is None]
        overdue = [loan for loan in active if self._due_date(loan) < today]
        copies = sum(book.get("total_copies", 0) for book in books.values())

        intro = tk.Frame(self.body, bg=BG)
        intro.pack(fill="x", pady=(0, 25))
        tk.Label(intro, text="COLLECTION OVERVIEW", bg=BG, fg=ACCENT,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w", pady=(0, 7))
        tk.Label(intro, text="Your library, in focus.", bg=BG, fg=INK,
                 font=("Georgia", 25)).pack(anchor="w")
        tk.Label(intro, text="A calm overview of your collection and daily activity.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(7, 0))

        cards = tk.Frame(self.body, bg=BG)
        cards.pack(fill="x", pady=(0, 22))
        for title, value, note, color in (
            ("BOOK TITLES", len(books), f"{copies} copies in collection", ACCENT),
            ("REGISTERED STUDENTS", len(students), "Active library members", "#78836b"),
            ("BOOKS ON LOAN", len(active), "Currently checked out", GREEN),
            ("OVERDUE", len(overdue), "Needs follow-up" if overdue else "Everything is on time", RED),
        ):
            card = self._panel(cards)
            card.pack(side="left", fill="both", expand=True, padx=(0, 12))
            tk.Frame(card, bg=color, height=2).pack(fill="x")
            tk.Label(card, text=title, bg=PANEL, fg=MUTED,
                     font=("Segoe UI Semibold", 8)).pack(anchor="w", padx=18, pady=(18, 8))
            tk.Label(card, text=str(value), bg=PANEL, fg=INK,
                     font=("Georgia", 27)).pack(anchor="w", padx=18)
            tk.Label(card, text=note, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(4, 18))

        bottom = tk.Frame(self.body, bg=BG)
        bottom.pack(fill="both", expand=True)
        recent_panel = self._panel(bottom)
        recent_panel.pack(side="left", fill="both", expand=True, padx=(0, 12))
        tk.Label(recent_panel, text="Recent activity", bg=PANEL, fg=INK,
                 font=("Georgia", 14)).pack(anchor="w", padx=20, pady=(20, 10))
        recent = sorted(loans, key=lambda loan: loan.get("issued_at", ""), reverse=True)[:6]
        if not recent:
            tk.Label(recent_panel, text="No borrowing activity yet.", bg=PANEL,
                     fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=14)
        for loan in recent:
            student = self.library.data["students"].get(loan.get("admission_number"), {})
            book = books.get(loan.get("book_id"), {})
            status = "Returned" if loan.get("returned_at") else "On loan"
            row = tk.Frame(recent_panel, bg=PANEL)
            row.pack(fill="x", padx=20, pady=9)
            tk.Label(row, text=book.get("title", "Unknown book"), bg=PANEL, fg=INK,
                     font=("Segoe UI Semibold", 10)).pack(anchor="w")
            tk.Label(row, text=f"{student.get('name', 'Unknown student')}  ·  "
                               f"{readable_date(loan.get('issued_at'))}  ·  {status}",
                     bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 0))

        quick = self._panel(bottom, width=250)
        quick.pack(side="left", fill="y")
        quick.pack_propagate(False)
        tk.Label(quick, text="Quick actions", bg=PANEL, fg=INK,
                 font=("Georgia", 14)).pack(anchor="w", padx=19, pady=(20, 14))
        for label, callback in (
            ("Add a book", lambda: self._record_dialog("book")),
            ("Add a student", lambda: self._record_dialog("student")),
            ("Issue a book", self._issue_dialog),
            ("View overdue loans", self._show_overdue),
        ):
            self._button(quick, label, callback, subtle=True).pack(fill="x", padx=16, pady=5)

    def _records_page(self, kind):
        self.table_kind = kind.lower()
        toolbar = tk.Frame(self.body, bg=BG)
        toolbar.pack(fill="x", pady=(0, 14))
        search = tk.Entry(toolbar, textvariable=self.search_var, relief="flat",
                          bg=PANEL, fg=INK, insertbackground=INK,
                          font=("Segoe UI", 10), highlightthickness=1,
                          highlightbackground="#e2dbcf")
        search.pack(side="left", fill="x", expand=True, ipady=10, padx=(0, 12))

        if kind == "Books":
            self._button(toolbar, "Add book", lambda: self._record_dialog("book")).pack(side="left", padx=4)
            self._button(toolbar, "Edit", lambda: self._edit_selected("book"), subtle=True).pack(side="left", padx=4)
            self._button(toolbar, "Delete", lambda: self._delete_selected("book"),
                         subtle=True, danger=True).pack(side="left", padx=4)
            columns = ("id", "title", "author", "genre", "available")
            headings = ("ID", "TITLE", "AUTHOR", "GENRE", "AVAILABLE")
            widths = (75, 270, 190, 130, 100)
        elif kind == "Students":
            self._button(toolbar, "Add student", lambda: self._record_dialog("student")).pack(side="left", padx=4)
            self._button(toolbar, "Edit", lambda: self._edit_selected("student"), subtle=True).pack(side="left", padx=4)
            self._button(toolbar, "Delete", lambda: self._delete_selected("student"),
                         subtle=True, danger=True).pack(side="left", padx=4)
            columns = ("id", "name", "class", "loans")
            headings = ("ADMISSION NO.", "STUDENT", "CLASS / SECTION", "ACTIVE LOANS")
            widths = (150, 280, 180, 130)
        else:
            self._button(toolbar, "Issue book", self._issue_dialog).pack(side="left", padx=4)
            self._button(toolbar, "Return selected", self._return_selected,
                         subtle=True).pack(side="left", padx=4)
            columns = ("student", "book", "issued", "due", "status")
            headings = ("STUDENT", "BOOK", "ISSUED", "DUE DATE", "STATUS")
            widths = (220, 260, 130, 130, 120)

        table_panel = self._panel(self.body)
        table_panel.pack(fill="both", expand=True)
        table_frame = tk.Frame(table_panel, bg=PANEL)
        table_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        for column, heading, width in zip(columns, headings, widths):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=70, anchor="w")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree.tag_configure("overdue", foreground=RED)
        self.tree.tag_configure("available", foreground=GREEN)
        self.refresh_table()

    def refresh_table(self):
        if not self.tree or not self.table_kind:
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        query = self.search_var.get().strip().casefold()
        data = self.library.data
        if self.table_kind == "books":
            for book_id, book in sorted(data["books"].items(), key=lambda item: item[1]["title"].casefold()):
                values = (book_id, book["title"], book["author"], book.get("genre", ""),
                          f'{book["available_copies"]} / {book["total_copies"]}')
                if self._matches(query, values):
                    self.tree.insert("", "end", iid=book_id, values=values,
                                     tags=("available",) if book["available_copies"] else ())
        elif self.table_kind == "students":
            for student_id, student in sorted(data["students"].items(),
                                              key=lambda item: item[1]["name"].casefold()):
                active_count = sum(loan.get("admission_number") == student_id
                                   and loan.get("returned_at") is None for loan in data["loans"])
                values = (student_id, student["name"], student.get("class_and_section", ""), active_count)
                if self._matches(query, values):
                    self.tree.insert("", "end", iid=student_id, values=values)
        else:
            today = date.today()
            for index, loan in enumerate(data["loans"]):
                student = data["students"].get(loan.get("admission_number"), {})
                book = data["books"].get(loan.get("book_id"), {})
                due = self._due_date(loan)
                active = loan.get("returned_at") is None
                status = "Overdue" if active and due < today else ("On loan" if active else "Returned")
                values = (
                    f'{student.get("name", "Unknown")} ({loan.get("admission_number", "?")})',
                    f'{book.get("title", "Unknown")} ({loan.get("book_id", "?")})',
                    readable_date(loan.get("issued_at")), due.strftime("%d %b %Y"), status,
                )
                if self._matches(query, values):
                    tags = ("overdue",) if status == "Overdue" else ()
                    self.tree.insert("", "end", iid=str(index), values=values, tags=tags)

    @staticmethod
    def _matches(query, values):
        return not query or query in " ".join(str(value) for value in values).casefold()

    @staticmethod
    def _due_date(loan):
        due_at = loan.get("due_at")
        if due_at:
            try:
                return date.fromisoformat(due_at[:10])
            except ValueError:
                pass
        try:
            issued = datetime.fromisoformat(loan["issued_at"].replace("Z", "+00:00"))
            return (issued + timedelta(days=14)).date()
        except (KeyError, TypeError, ValueError):
            return date.today()

    def _record_dialog(self, kind, record_id=None):
        is_book = kind == "book"
        records = self.library.data["books" if is_book else "students"]
        existing = records.get(record_id, {}) if record_id else {}
        dialog = tk.Toplevel(self.root)
        dialog.title(("Edit " if record_id else "Add ") + ("book" if is_book else "student"))
        dialog.configure(bg=BG)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = tk.Frame(dialog, bg=PANEL, padx=24, pady=22)
        frame.pack(fill="both", expand=True, padx=12, pady=12)
        tk.Label(frame, text=("Edit " if record_id else "Add ") + ("book" if is_book else "student"),
                 bg=PANEL, fg=INK, font=("Segoe UI Semibold", 16)).grid(
                     row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))
        fields = ([("Book ID", "id", record_id or ""),
                   ("Title", "title", existing.get("title", "")),
                   ("Author", "author", existing.get("author", "")),
                   ("Genre", "genre", existing.get("genre", "")),
                   ("Total copies", "copies", existing.get("total_copies", 1))]
                  if is_book else
                  [("Admission number", "id", record_id or ""),
                   ("Student name", "name", existing.get("name", "")),
                   ("Class and section", "class", existing.get("class_and_section", ""))])
        entries = {}
        for row, (label, key, value) in enumerate(fields, start=1):
            tk.Label(frame, text=label, bg=PANEL, fg=MUTED,
                     font=("Segoe UI Semibold", 9)).grid(row=row, column=0, sticky="w", pady=6)
            entry = tk.Entry(frame, width=32, relief="flat", bg="#f8f6f0",
                             fg=INK, font=("Segoe UI", 10), highlightthickness=1,
                             highlightbackground="#e2dbcf")
            entry.grid(row=row, column=1, sticky="ew", padx=(18, 0), ipady=7, pady=5)
            entry.insert(0, str(value))
            if key == "id" and record_id is not None:
                entry.configure(state="disabled")
            entries[key] = entry

        def save_record():
            values = {key: entry.get().strip() for key, entry in entries.items()}
            if any(not value for key, value in values.items() if key not in ("genre",)):
                messagebox.showerror("Missing information", "Please complete all required fields.", parent=dialog)
                return
            new_record_id = record_id or ""
            if not record_id:
                try:
                    numeric_id = int(values["id"])
                    if numeric_id < 1:
                        raise ValueError
                    new_record_id = str(numeric_id)
                except ValueError:
                    messagebox.showerror("Invalid ID", "The ID must be a positive whole number.", parent=dialog)
                    return
            if is_book:
                try:
                    total = int(values["copies"])
                    if total < 1:
                        raise ValueError
                except ValueError:
                    messagebox.showerror("Invalid copies", "Total copies must be at least 1.", parent=dialog)
                    return
                if record_id:
                    issued = existing["total_copies"] - existing["available_copies"]
                    if total < issued:
                        messagebox.showerror("Copies in use",
                                             "Total copies cannot be less than the number currently loaned.",
                                             parent=dialog)
                        return
                    updated = dict(existing, title=values["title"], author=values["author"],
                                   genre=values["genre"], total_copies=total,
                                   available_copies=total - issued)
                    records[record_id] = updated
                else:
                    if new_record_id in records:
                        messagebox.showerror("Duplicate ID", "A book with this ID already exists.", parent=dialog)
                        return
                    records[new_record_id] = {
                        "title": values["title"], "author": values["author"],
                        "genre": values["genre"], "total_copies": total,
                        "available_copies": total,
                    }
            else:
                if record_id:
                    records[record_id].update(name=values["name"],
                                              class_and_section=values["class"])
                else:
                    if new_record_id in records:
                        messagebox.showerror("Duplicate ID", "A student with this ID already exists.", parent=dialog)
                        return
                    records[new_record_id] = {"name": values["name"],
                                              "class_and_section": values["class"]}
            if self._save_or_rollback(dialog):
                dialog.destroy()
                self._refresh_current()

        controls = tk.Frame(frame, bg=PANEL)
        controls.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="e", pady=(18, 0))
        self._button(controls, "Cancel", dialog.destroy, subtle=True).pack(side="left", padx=5)
        self._button(controls, "Save", save_record).pack(side="left", padx=5)
        dialog.bind("<Return>", lambda _event: save_record())
        dialog.update_idletasks()
        dialog.geometry(f"+{self.root.winfo_rootx() + 180}+{self.root.winfo_rooty() + 100}")

    def _edit_selected(self, kind):
        selection = self.tree.selection() if self.tree else ()
        if not selection:
            messagebox.showinfo("Select a record", f"Choose a {kind} to edit.", parent=self.root)
            return
        self._record_dialog(kind, selection[0])

    def _delete_selected(self, kind):
        selection = self.tree.selection() if self.tree else ()
        if not selection:
            messagebox.showinfo("Select a record", f"Choose a {kind} to delete.", parent=self.root)
            return
        record_id = selection[0]
        key = "books" if kind == "book" else "students"
        active = any(loan.get("returned_at") is None and loan.get(
            "book_id" if kind == "book" else "admission_number") == record_id
                     for loan in self.library.data["loans"])
        if active:
            messagebox.showerror("Cannot delete", "Return all active loans for this record first.",
                                 parent=self.root)
            return
        label = self.library.data[key][record_id].get("title" if kind == "book" else "name", record_id)
        if not messagebox.askyesno("Confirm deletion", f"Delete {label}?", parent=self.root):
            return
        del self.library.data[key][record_id]
        if self._save_or_rollback():
            self.refresh_table()

    def _issue_dialog(self):
        students = self.library.data["students"]
        books = self.library.data["books"]
        available = {key: book for key, book in books.items() if book.get("available_copies", 0) > 0}
        if not students or not available:
            messagebox.showinfo("Cannot issue a book",
                                "Add a student and make sure at least one book copy is available.",
                                parent=self.root)
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Issue a book")
        dialog.configure(bg=BG)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = tk.Frame(dialog, bg=PANEL, padx=24, pady=22)
        frame.pack(fill="both", expand=True, padx=12, pady=12)
        tk.Label(frame, text="Issue a book", bg=PANEL, fg=INK,
                 font=("Segoe UI Semibold", 16)).pack(anchor="w", pady=(0, 16))
        tk.Label(frame, text="STUDENT", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w")
        student_options = {f'{student["name"]} ({student_id})': student_id
                           for student_id, student in students.items()}
        student_choice = ttk.Combobox(frame, values=list(student_options), state="readonly", width=38)
        student_choice.pack(fill="x", pady=(5, 14), ipady=4)
        student_choice.current(0)
        tk.Label(frame, text="BOOK", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w")
        book_options = {f'{book["title"]} — {book["author"]} ({book_id})': book_id
                        for book_id, book in available.items()}
        book_choice = ttk.Combobox(frame, values=list(book_options), state="readonly", width=38)
        book_choice.pack(fill="x", pady=(5, 14), ipady=4)
        book_choice.current(0)
        tk.Label(frame, text="LOAN PERIOD (DAYS)", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w")
        days = tk.Spinbox(frame, from_=1, to=90, width=8, relief="flat",
                          bg="#f8f6f0", font=("Segoe UI", 10))
        days.delete(0, "end")
        days.insert(0, "14")
        days.pack(anchor="w", pady=(5, 14), ipady=5)

        def issue():
            student_id = student_options[student_choice.get()]
            book_id = book_options[book_choice.get()]
            if any(loan.get("admission_number") == student_id
                   and loan.get("book_id") == book_id
                   and loan.get("returned_at") is None for loan in self.library.data["loans"]):
                messagebox.showerror("Already borrowed",
                                     "This student already has an active copy of this book.", parent=dialog)
                return
            try:
                duration = int(days.get())
                if duration < 1 or duration > 90:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid loan period", "Enter a number from 1 to 90.", parent=dialog)
                return
            self.library.data["loans"].append({
                "book_id": book_id,
                "admission_number": student_id,
                "issued_at": datetime.now(timezone.utc).isoformat(),
                "due_at": (date.today() + timedelta(days=duration)).isoformat(),
                "returned_at": None,
            })
            self.library.data["books"][book_id]["available_copies"] -= 1
            if self._save_or_rollback(dialog):
                dialog.destroy()
                self._refresh_current()

        controls = tk.Frame(frame, bg=PANEL)
        controls.pack(anchor="e", pady=(4, 0))
        self._button(controls, "Cancel", dialog.destroy, subtle=True).pack(side="left", padx=5)
        self._button(controls, "Confirm issue", issue).pack(side="left", padx=5)

    def _return_selected(self):
        selected = self.tree.selection() if self.tree else ()
        if not selected:
            messagebox.showinfo("Select a loan", "Choose an active loan to return.", parent=self.root)
            return
        loan_index = int(selected[0])
        loan = self.library.data["loans"][loan_index]
        if loan.get("returned_at") is not None:
            messagebox.showinfo("Already returned", "This loan has already been returned.", parent=self.root)
            return
        if not messagebox.askyesno("Confirm return", "Mark this book as returned?", parent=self.root):
            return
        loan["returned_at"] = datetime.now(timezone.utc).isoformat()
        book = self.library.data["books"].get(loan.get("book_id"))
        if book:
            book["available_copies"] = min(book["total_copies"], book["available_copies"] + 1)
        if self._save_or_rollback():
            self.refresh_table()

    def _save_or_rollback(self, parent=None):
        try:
            self.library.save()
            return True
        except RuntimeError as error:
            messagebox.showerror("Could not save changes", str(error), parent=parent or self.root)
            try:
                self.library.data = self.library.load()
            except RuntimeError as load_error:
                messagebox.showerror("Could not reload data", str(load_error), parent=self.root)
            return False

    def _refresh_current(self):
        if self.page == "Dashboard":
            self.show_page("Dashboard")
        else:
            self.refresh_table()

    def _show_overdue(self):
        self.show_page("Loans")
        self.search_var.set("Overdue")

    def export_csv(self):
        kind = self.table_kind
        if not kind:
            kind = "loans"
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Export library records",
            defaultextension=".csv", filetypes=[("CSV file", "*.csv")],
            initialfile=f"library_{kind}.csv",
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                if kind == "books":
                    writer.writerow(("Book ID", "Title", "Author", "Genre", "Total copies", "Available copies"))
                    for book_id, book in self.library.data["books"].items():
                        writer.writerow((book_id, book["title"], book["author"], book.get("genre", ""),
                                         book["total_copies"], book["available_copies"]))
                elif kind == "students":
                    writer.writerow(("Admission number", "Name", "Class and section"))
                    for student_id, student in self.library.data["students"].items():
                        writer.writerow((student_id, student["name"], student.get("class_and_section", "")))
                else:
                    writer.writerow(("Admission number", "Student", "Book ID", "Book", "Issued",
                                     "Due date", "Returned", "Status"))
                    for loan in self.library.data["loans"]:
                        student = self.library.data["students"].get(loan.get("admission_number"), {})
                        book = self.library.data["books"].get(loan.get("book_id"), {})
                        active = loan.get("returned_at") is None
                        status = "Overdue" if active and self._due_date(loan) < date.today() else (
                            "On loan" if active else "Returned")
                        writer.writerow((loan.get("admission_number", ""), student.get("name", ""),
                                         loan.get("book_id", ""), book.get("title", ""),
                                         loan.get("issued_at", ""), loan.get("due_at", ""),
                                         loan.get("returned_at", ""), status))
        except OSError as error:
            messagebox.showerror("Export failed", str(error), parent=self.root)
            return
        messagebox.showinfo("Export complete", f"CSV saved to:\n{path}", parent=self.root)

    def backup_data(self):
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Back up library data",
            defaultextension=".json", filetypes=[("JSON file", "*.json")],
            initialfile=f"library_backup_{date.today().isoformat()}.json",
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                json.dump(self.library.data, file, indent=2, ensure_ascii=False)
        except OSError as error:
            messagebox.showerror("Backup failed", str(error), parent=self.root)
            return
        messagebox.showinfo("Backup complete", f"Backup saved to:\n{path}", parent=self.root)


def main():
    try:
        library = Library()
    except RuntimeError as error:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Library data error", str(error), parent=root)
        root.destroy()
        return
    root = tk.Tk()
    LibraryApp(root, library)
    root.mainloop()


if __name__ == "__main__":
    main()
