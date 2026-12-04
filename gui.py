"""Football Player Management System: graphical version (tkinter).

Uses the same models.py and players.json as the console version, so
both programs share the same data.

Run with:  python football_gui.py
"""

import os
import tkinter as tk
from tkinter import messagebox, ttk

from models import load_team, save_team

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "players.json")

# (attribute, heading text, column width in pixels)
COLUMNS = (
    ("id", "ID", 50),
    ("name", "Name", 180),
    ("position", "Position", 120),
    ("jersey_number", "No.", 55),
    ("age", "Age", 55),
    ("appearances", "Apps", 65),
    ("goals", "Goals", 65),
    ("assists", "Assists", 65),
)

POSITIONS = ("Goalkeeper", "Defender", "Midfielder", "Forward")

# Light row colours by position type
POSITION_COLORS = {
    "keeper": "#fff6d6",
    "defender": "#dcecff",
    "midfielder": "#dff5e1",
    "forward": "#ffe0e0",
}


def position_tag(position):
    lowered = position.lower()
    if "goal" in lowered:
        return "keeper"
    if "def" in lowered:
        return "defender"
    if "mid" in lowered:
        return "midfielder"
    if "for" in lowered or "strik" in lowered or "wing" in lowered:
        return "forward"
    return "other"


def describe_leaders(leaders):
    best, players = leaders
    if not players:
        return "none yet"
    return f"{', '.join(p.name for p in players)} ({best})"


# ---------------------------------------------------------------------------
# Add / Edit dialog
# ---------------------------------------------------------------------------

class PlayerDialog(tk.Toplevel):
    FIELDS = (
        ("name", "Name"),
        ("age", "Age (16-60)"),
        ("position", "Position"),
        ("jersey_number", "Jersey number (1-99)"),
        ("goals", "Goals"),
        ("assists", "Assists"),
        ("appearances", "Appearances"),
    )
    TEXT_FIELDS = ("name", "position")

    def __init__(self, parent, team, player, on_done):
        super().__init__(parent)
        self.title("Edit Player" if player else "Add Player")
        self.transient(parent)
        self.resizable(False, False)

        self.team = team
        self.player = player
        self.on_done = on_done
        self.vars = {}

        for row, (field, label) in enumerate(self.FIELDS):
            ttk.Label(self, text=label).grid(row=row, column=0, sticky="e",
                                             padx=(14, 6), pady=4)
            if player is not None:
                initial = str(getattr(player, field))
            else:
                initial = "0" if field in ("goals", "assists", "appearances") else ""
            var = tk.StringVar(value=initial)
            if field == "position":
                widget = ttk.Combobox(self, textvariable=var, values=POSITIONS, width=22)
            else:
                widget = ttk.Entry(self, textvariable=var, width=25)
            widget.grid(row=row, column=1, padx=(0, 14), pady=4)
            if row == 0:
                widget.focus_set()
            self.vars[field] = var

        self.error = tk.StringVar()
        ttk.Label(self, textvariable=self.error, foreground="#c0392b",
                  wraplength=280).grid(row=len(self.FIELDS), column=0, columnspan=2,
                                       padx=14, pady=(2, 0))

        buttons = ttk.Frame(self)
        buttons.grid(row=len(self.FIELDS) + 1, column=0, columnspan=2, pady=12)
        ttk.Button(buttons, text="Save", command=self.submit).pack(side="left", padx=6)
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=6)

        self.bind("<Return>", lambda event: self.submit())
        self.bind("<Escape>", lambda event: self.destroy())

        # Centre over the main window, then make the dialog modal.
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def submit(self):
        values = {}
        for field, label in self.FIELDS:
            raw = self.vars[field].get().strip()
            if field in self.TEXT_FIELDS:
                values[field] = raw
            else:
                try:
                    values[field] = int(raw)
                except ValueError:
                    self.error.set(f"{label.split(' (')[0]} must be a whole number.")
                    return

        try:
            if self.player is None:
                self.team.create_player(**values)
            else:
                self.team.update(self.player.id, **values)
        except ValueError as error:
            self.error.set(str(error))
            return

        self.destroy()
        self.on_done()


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.geometry("900x560")
        self.minsize(780, 420)

        self.team, warnings = load_team(DATA_FILE)
        self.dirty = False
        self.sort_field = None
        self.sort_desc = False

        self.search_var = tk.StringVar()
        self.position_var = tk.StringVar()
        self.goals_var = tk.StringVar()

        self._build_toolbar()
        self._build_filters()
        self._build_table()
        self._build_status_bar()

        for var in (self.search_var, self.position_var, self.goals_var):
            var.trace_add("write", lambda *args: self.refresh())

        self.bind("<Control-n>", lambda event: self.add_player())
        self.bind("<Control-s>", lambda event: self.save())
        self.bind("<Delete>", lambda event: self.delete_player())
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.refresh()
        self._update_title()

        if warnings:
            self.after(200, lambda: messagebox.showwarning(
                "Data file warning", "\n\n".join(warnings)))

    # --- layout ------------------------------------------------------------

    def _build_toolbar(self):
        bar = ttk.Frame(self, padding=(10, 10, 10, 4))
        bar.pack(fill="x")
        ttk.Button(bar, text="Add Player", command=self.add_player).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Edit", command=self.edit_player).pack(side="left", padx=6)
        ttk.Button(bar, text="Delete", command=self.delete_player).pack(side="left", padx=6)
        ttk.Button(bar, text="Save", command=self.save).pack(side="left", padx=6)

    def _build_filters(self):
        bar = ttk.LabelFrame(self, text="Search and filter", padding=(10, 6))
        bar.pack(fill="x", padx=10, pady=4)

        ttk.Label(bar, text="Name or No.:").pack(side="left")
        ttk.Entry(bar, textvariable=self.search_var, width=18).pack(side="left", padx=(4, 14))

        ttk.Label(bar, text="Position:").pack(side="left")
        ttk.Combobox(bar, textvariable=self.position_var, values=("",) + POSITIONS,
                     width=14).pack(side="left", padx=(4, 14))

        ttk.Label(bar, text="Min goals:").pack(side="left")
        ttk.Entry(bar, textvariable=self.goals_var, width=5).pack(side="left", padx=(4, 14))

        ttk.Button(bar, text="Clear", command=self.clear_filters).pack(side="left")

    def _build_table(self):
        frame = ttk.Frame(self, padding=(10, 4))
        frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(frame, columns=[c[0] for c in COLUMNS],
                                 show="headings", selectmode="browse")
        for attr, title, width in COLUMNS:
            self.tree.heading(attr, text=title, command=lambda a=attr: self.sort_by(a))
            self.tree.column(attr, width=width, anchor="w" if attr in ("name", "position") else "center")

        for tag, color in POSITION_COLORS.items():
            self.tree.tag_configure(tag, background=color)

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda event: self.edit_player())

    def _build_status_bar(self):
        bar = ttk.Frame(self, padding=(10, 4, 10, 8))
        bar.pack(fill="x")
        self.stats_label = ttk.Label(bar, text="")
        self.stats_label.pack(side="left")
        self.showing_label = ttk.Label(bar, text="")
        self.showing_label.pack(side="right")

    # --- showing data ------------------------------------------------------

    def _ordered_players(self):
        if self.sort_field is None:
            return self.team.players
        if self.sort_field == "id":
            return sorted(self.team.players, key=lambda p: p.id, reverse=self.sort_desc)
        return self.team.sorted_by(self.sort_field, descending=self.sort_desc)

    def _visible_players(self):
        position = self.position_var.get().strip() or None
        goals_text = self.goals_var.get().strip()
        min_goals = int(goals_text) if goals_text.isdigit() else None

        matches = {p.id for p in self.team.filter(position=position, min_goals=min_goals)}
        keyword = self.search_var.get().strip()
        if keyword:
            matches &= {p.id for p in self.team.search(keyword)}
        return [p for p in self._ordered_players() if p.id in matches]

    def refresh(self):
        selected = self.tree.selection()
        self.tree.delete(*self.tree.get_children())

        rows = self._visible_players()
        for p in rows:
            values = [getattr(p, attr) for attr, _, _ in COLUMNS]
            self.tree.insert("", "end", iid=str(p.id), values=values,
                             tags=(position_tag(p.position),))

        if selected and self.tree.exists(selected[0]):
            self.tree.selection_set(selected[0])

        for attr, title, _ in COLUMNS:
            arrow = ""
            if attr == self.sort_field:
                arrow = " ▼" if self.sort_desc else " ▲"
            self.tree.heading(attr, text=title + arrow)

        self.showing_label.config(text=f"Showing {len(rows)} of {len(self.team)}")

        stats = self.team.statistics()
        if stats is None:
            self.stats_label.config(text="No players yet. Click 'Add Player' to start.")
        else:
            self.stats_label.config(text=(
                f"Avg age {stats['average_age']:.1f}   |   "
                f"Goals {stats['total_goals']}   |   Assists {stats['total_assists']}   |   "
                f"Top scorer: {describe_leaders(stats['top_scorers'])}   |   "
                f"Top assister: {describe_leaders(stats['top_assisters'])}"
            ))

    def _update_title(self):
        marker = " *" if self.dirty else ""
        self.title(f"Football Player Management{marker}")

    # --- actions -----------------------------------------------------------

    def sort_by(self, field):
        """Click a column heading: first click sorts ascending, second descending."""
        if self.sort_field == field:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_field = field
            self.sort_desc = False
        self.refresh()

    def clear_filters(self):
        self.search_var.set("")
        self.position_var.set("")
        self.goals_var.set("")

    def selected_player(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Select a player", "Click a player in the list first.")
            return None
        return self.team.get(int(selection[0]))

    def changed(self):
        self.dirty = True
        self._update_title()
        self.refresh()

    def add_player(self):
        PlayerDialog(self, self.team, None, self.changed)

    def edit_player(self):
        player = self.selected_player()
        if player is not None:
            PlayerDialog(self, self.team, player, self.changed)

    def delete_player(self):
        player = self.selected_player()
        if player is None:
            return
        if messagebox.askyesno("Delete player",
                               f"Delete {player.name} (No. {player.jersey_number})?"):
            self.team.remove(player.id)
            self.changed()

    def save(self):
        try:
            save_team(self.team, DATA_FILE)
        except OSError:
            messagebox.showerror("Save failed", "Unable to save player data.")
            return False
        self.dirty = False
        self._update_title()
        return True

    def on_close(self):
        if self.dirty:
            answer = messagebox.askyesnocancel(
                "Unsaved changes", "Save your changes before closing?")
            if answer is None:          # Cancel: stay open
                return
            if answer and not self.save():
                return                  # Save failed: stay open
        self.destroy()


if __name__ == "__main__":
    App().mainloop()