import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

DB = "meetingdesk.db"

class MeetingDesk:
    def __init__(self, root):
        self.root = root
        self.root.title("MeetingDesk - Meeting Scheduler")
        self.root.geometry("1000x620")
        self.selected_id = None
        self.create_db()
        self.build_ui()
        self.load_data()

    def db(self):
        return sqlite3.connect(DB)

    def create_db(self):
        with self.db() as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS meetings(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    date TEXT NOT NULL,
                    time TEXT NOT NULL,
                    venue TEXT NOT NULL,
                    organiser TEXT NOT NULL,
                    description TEXT,
                    status TEXT NOT NULL DEFAULT 'Scheduled'
                )
            """)

    def build_ui(self):
        tk.Label(self.root, text="MeetingDesk - Meeting Scheduler",
                 font=("Arial", 22, "bold"), fg="#17365D").pack(pady=12)

        form = ttk.LabelFrame(self.root, text="Meeting Details", padding=12)
        form.pack(fill="x", padx=15)

        self.title_v = tk.StringVar()
        self.date_v = tk.StringVar()
        self.time_v = tk.StringVar()
        self.venue_v = tk.StringVar()
        self.organiser_v = tk.StringVar()
        self.status_v = tk.StringVar(value="Scheduled")

        fields = [
            ("Meeting Title", self.title_v, 0, 0),
            ("Date (DD-MM-YYYY)", self.date_v, 0, 2),
            ("Time (10:30 AM)", self.time_v, 1, 0),
            ("Venue / Link", self.venue_v, 1, 2),
            ("Organiser", self.organiser_v, 2, 0),
        ]
        for label, var, row, col in fields:
            ttk.Label(form, text=label).grid(row=row, column=col, padx=5, pady=6, sticky="w")
            ttk.Entry(form, textvariable=var, width=32).grid(row=row, column=col+1, padx=5, pady=6)

        ttk.Label(form, text="Status").grid(row=2, column=2, padx=5, sticky="w")
        ttk.Combobox(form, textvariable=self.status_v,
                     values=["Scheduled", "Completed", "Cancelled"],
                     state="readonly", width=29).grid(row=2, column=3, padx=5, pady=6)

        ttk.Label(form, text="Description / Agenda").grid(row=3, column=0, sticky="nw", padx=5)
        self.desc = tk.Text(form, height=3, width=70)
        self.desc.grid(row=3, column=1, columnspan=3, padx=5, pady=6, sticky="ew")

        actions = ttk.Frame(self.root)
        actions.pack(fill="x", padx=15, pady=10)
        for label, command in [
            ("Add Meeting", self.add),
            ("Update Selected", self.update),
            ("Cancel Meeting", self.cancel),
            ("Delete Selected", self.delete),
            ("Clear", self.clear)
        ]:
            ttk.Button(actions, text=label, command=command).pack(side="left", padx=4)

        search = ttk.Frame(self.root)
        search.pack(fill="x", padx=15, pady=5)
        ttk.Label(search, text="Search:").pack(side="left")
        self.search_v = tk.StringVar()
        entry = ttk.Entry(search, textvariable=self.search_v, width=35)
        entry.pack(side="left", padx=8)
        entry.bind("<KeyRelease>", lambda e: self.load_data())
        ttk.Button(search, text="Show All",
                   command=lambda: (self.search_v.set(""), self.load_data())).pack(side="left")

        frame = ttk.LabelFrame(self.root, text="Meeting Schedule", padding=8)
        frame.pack(fill="both", expand=True, padx=15, pady=10)
        cols = ("id", "title", "date", "time", "venue", "organiser", "status")
        self.table = ttk.Treeview(frame, columns=cols, show="headings")
        for col, heading, width in [
            ("id", "ID", 45), ("title", "Meeting Title", 180),
            ("date", "Date", 100), ("time", "Time", 100),
            ("venue", "Venue", 170), ("organiser", "Organiser", 130),
            ("status", "Status", 100)
        ]:
            self.table.heading(col, text=heading)
            self.table.column(col, width=width, anchor="center")
        ybar = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=ybar.set)
        self.table.pack(side="left", fill="both", expand=True)
        ybar.pack(side="right", fill="y")
        self.table.bind("<<TreeviewSelect>>", self.select_row)

    def get_form(self):
        title, date, time = self.title_v.get().strip(), self.date_v.get().strip(), self.time_v.get().strip()
        venue, organiser = self.venue_v.get().strip(), self.organiser_v.get().strip()
        if not all([title, date, time, venue, organiser]):
            messagebox.showwarning("Missing Details", "Please fill all required fields.")
            return None
        try:
            datetime.strptime(date, "%d-%m-%Y")
        except ValueError:
            messagebox.showerror("Invalid Date", "Use DD-MM-YYYY format.")
            return None
        try:
            datetime.strptime(time.upper(), "%I:%M %p")
        except ValueError:
            messagebox.showerror("Invalid Time", "Use format like 10:30 AM.")
            return None
        return (title, date, time.upper(), venue, organiser,
                self.desc.get("1.0", "end").strip(), self.status_v.get())

    def add(self):
        data = self.get_form()
        if data is None: return
        with self.db() as con:
            con.execute("""INSERT INTO meetings
                (title,date,time,venue,organiser,description,status)
                VALUES(?,?,?,?,?,?,?)""", data)
        messagebox.showinfo("Success", "Meeting added successfully.")
        self.clear()
        self.load_data()

    def update(self):
        if self.selected_id is None:
            messagebox.showwarning("Select Meeting", "Select a meeting from the table.")
            return
        data = self.get_form()
        if data is None: return
        with self.db() as con:
            con.execute("""UPDATE meetings SET title=?,date=?,time=?,venue=?,
                organiser=?,description=?,status=? WHERE id=?""", data + (self.selected_id,))
        messagebox.showinfo("Updated", "Meeting updated successfully.")
        self.clear()
        self.load_data()

    def cancel(self):
        if self.selected_id is None:
            messagebox.showwarning("Select Meeting", "Select a meeting first.")
            return
        with self.db() as con:
            con.execute("UPDATE meetings SET status='Cancelled' WHERE id=?", (self.selected_id,))
        messagebox.showinfo("Cancelled", "Meeting marked as cancelled.")
        self.clear()
        self.load_data()

    def delete(self):
        if self.selected_id is None:
            messagebox.showwarning("Select Meeting", "Select a meeting first.")
            return
        if not messagebox.askyesno("Confirm", "Permanently delete this meeting?"):
            return
        with self.db() as con:
            con.execute("DELETE FROM meetings WHERE id=?", (self.selected_id,))
        self.clear()
        self.load_data()
        messagebox.showinfo("Deleted", "Meeting deleted successfully.")

    def load_data(self):
        for item in self.table.get_children():
            self.table.delete(item)
        key = "%" + self.search_v.get().strip() + "%"
        with self.db() as con:
            rows = con.execute("""SELECT id,title,date,time,venue,organiser,status
                FROM meetings WHERE title LIKE ? OR venue LIKE ? OR organiser LIKE ? OR status LIKE ?
                ORDER BY date,time""", (key, key, key, key)).fetchall()
        for row in rows:
            self.table.insert("", "end", values=row)

    def select_row(self, event=None):
        chosen = self.table.selection()
        if not chosen: return
        self.selected_id = int(self.table.item(chosen[0], "values")[0])
        with self.db() as con:
            row = con.execute("""SELECT title,date,time,venue,organiser,description,status
                FROM meetings WHERE id=?""", (self.selected_id,)).fetchone()
        if row:
            self.title_v.set(row[0]); self.date_v.set(row[1]); self.time_v.set(row[2])
            self.venue_v.set(row[3]); self.organiser_v.set(row[4]); self.status_v.set(row[6])
            self.desc.delete("1.0", "end"); self.desc.insert("1.0", row[5] or "")

    def clear(self):
        self.selected_id = None
        for var in (self.title_v, self.date_v, self.time_v, self.venue_v, self.organiser_v):
            var.set("")
        self.status_v.set("Scheduled")
        self.desc.delete("1.0", "end")
        for item in self.table.selection():
            self.table.selection_remove(item)

if __name__ == "__main__":
    window = tk.Tk()
    app = MeetingDesk(window)
    window.mainloop()