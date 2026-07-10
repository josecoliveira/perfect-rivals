import json
import tkinter as tk
from tkinter import ttk, messagebox
from main import find_valid_teams
from preprocess import is_cache_valid, preprocess, get_cached_teams


class TeamFinderGUI:
    """Tkinter GUI for browsing and filtering valid Marvel Rivals team compositions."""

    def __init__(self, root):
        self.root = root
        self.root.title("Perfect Rivals - Team Finder")
        self.root.geometry("1100x700")

        # Load hero data (needed for hero names and required-hero filtering)
        with open("heroes.json", "r") as f:
            self.heroes_data = json.load(f)

        # Extract sorted unique hero names
        self.all_heroes = sorted(set(h["name"] for h in self.heroes_data))

        # Load or compute all valid teams (uses cache if up-to-date)
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        if not is_cache_valid():
            preprocess()
        self.all_teams = get_cached_teams()
        self.filtered_teams = self.all_teams
        self.root.config(cursor="")

        # Build UI
        self._build_filter_frame()
        self._build_table()

        # Populate table with all teams
        self._populate_table(self.filtered_teams)

    def _build_filter_frame(self):
        """Build the top filter panel with Required/Excluded listboxes and Apply button."""
        filter_frame = ttk.LabelFrame(self.root, text="Filters", padding=10)
        filter_frame.pack(fill="x", padx=10, pady=(10, 5))

        # --- Required Heroes ---
        req_frame = ttk.Frame(filter_frame)
        req_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        ttk.Label(req_frame, text="Required Heroes (must be in team):").pack(anchor="w")

        req_scroll = ttk.Scrollbar(req_frame, orient="vertical")
        self.required_listbox = tk.Listbox(
            req_frame, selectmode="multiple",
            yscrollcommand=req_scroll.set, height=8, exportselection=False
        )
        req_scroll.config(command=self.required_listbox.yview)
        for hero in self.all_heroes:
            self.required_listbox.insert(tk.END, hero)

        self.required_listbox.pack(side="left", fill="both", expand=True)
        req_scroll.pack(side="right", fill="y")

        # --- Excluded Heroes ---
        exc_frame = ttk.Frame(filter_frame)
        exc_frame.grid(row=0, column=1, sticky="nsew", padx=(0, 10))

        ttk.Label(exc_frame, text="Excluded Heroes (must NOT be in team):").pack(anchor="w")

        exc_scroll = ttk.Scrollbar(exc_frame, orient="vertical")
        self.excluded_listbox = tk.Listbox(
            exc_frame, selectmode="multiple",
            yscrollcommand=exc_scroll.set, height=8, exportselection=False
        )
        exc_scroll.config(command=self.excluded_listbox.yview)
        for hero in self.all_heroes:
            self.excluded_listbox.insert(tk.END, hero)

        self.excluded_listbox.pack(side="left", fill="both", expand=True)
        exc_scroll.pack(side="right", fill="y")

        # --- Action buttons & count ---
        action_frame = ttk.Frame(filter_frame)
        action_frame.grid(row=0, column=2, sticky="n", padx=(10, 0))

        ttk.Button(action_frame, text="Apply Filters", command=self._apply_filters).pack(pady=(0, 10))
        ttk.Button(action_frame, text="Clear Filters", command=self._clear_filters).pack(pady=(0, 10))

        self.count_label = ttk.Label(action_frame, text=f"Teams: {len(self.all_teams)}", font=("", 12, "bold"))
        self.count_label.pack()

        # Make columns resize proportionally
        filter_frame.columnconfigure(0, weight=1)
        filter_frame.columnconfigure(1, weight=1)

    def _build_table(self):
        """Build the scrollable results table using ttk.Treeview."""
        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        # Scrollbars
        v_scroll = ttk.Scrollbar(table_frame, orient="vertical")
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal")

        # Treeview
        columns = ("#", "Vanguard 1", "Vanguard 2", "Duelist 1", "Duelist 2", "Strategist 1", "Strategist 2")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings",
            yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set
        )

        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_by_column(c))
            if col == "#":
                self.tree.column(col, width=55, anchor="center", stretch=False)
            else:
                self.tree.column(col, width=140, anchor="center")

        v_scroll.config(command=self.tree.yview)
        h_scroll.config(command=self.tree.xview)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

    def _apply_filters(self):
        """Read selections from both listboxes and filter the teams table."""
        # Gather required heroes
        req_indices = self.required_listbox.curselection()
        required_heroes = [self.all_heroes[i] for i in req_indices]

        # Gather excluded heroes
        exc_indices = self.excluded_listbox.curselection()
        excluded_heroes = [self.all_heroes[i] for i in exc_indices]

        # Validate: same hero in both lists is contradictory
        overlap = set(required_heroes) & set(excluded_heroes)
        if overlap:
            names = ", ".join(sorted(overlap))
            messagebox.showwarning(
                "Contradictory Filters",
                f"The following hero(es) are in both Required and Excluded:\n\n{names}\n\n"
                "Please adjust your selections so a hero is not in both lists."
            )
            return

        self.root.config(cursor="watch")
        self.root.update_idletasks()

        # Apply required filter via the engine (more efficient)
        if required_heroes:
            teams = find_valid_teams(self.heroes_data, required_heroes=required_heroes)
        else:
            teams = self.all_teams

        # Apply excluded filter in-memory
        if excluded_heroes:
            teams = [t for t in teams if not any(h in excluded_heroes for h in t)]

        self.filtered_teams = teams
        self.count_label.config(text=f"Teams: {len(teams)}")
        self._populate_table(teams)

        self.root.config(cursor="")

    def _clear_filters(self):
        """Clear all listbox selections and reset the table to all teams."""
        self.required_listbox.selection_clear(0, tk.END)
        self.excluded_listbox.selection_clear(0, tk.END)

        self.filtered_teams = self.all_teams
        self.count_label.config(text=f"Teams: {len(self.all_teams)}")
        self._populate_table(self.all_teams)

    def _sort_by_column(self, col):
        """Sort the table by the given column (toggle ascending/descending)."""
        if not hasattr(self, "_sort_state"):
            self._sort_state = {}
        current_order = self._sort_state.get(col, None)

        col_index = ("#", "Vanguard 1", "Vanguard 2", "Duelist 1", "Duelist 2", "Strategist 1", "Strategist 2").index(col)

        # Sort filtered_teams by the hero name at col_index (0 is team #)
        if col == "#":
            # Sort by index (natural order)
            reverse = current_order == "asc"
            sorted_teams = list(self.filtered_teams)
            if reverse:
                sorted_teams.reverse()
        else:
            reverse = current_order == "asc"
            sorted_teams = sorted(
                self.filtered_teams,
                key=lambda t: t[col_index - 1],  # col_index 1 → t[0] (Vanguard 1)
                reverse=reverse
            )

        self._sort_state[col] = "desc" if reverse else "asc"
        self.filtered_teams = sorted_teams
        self._populate_table(sorted_teams)

    def _populate_table(self, teams):
        """Clear and re-populate the Treeview with the given teams list."""
        # Clear existing rows
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Batch insert all teams
        if not teams:
            return

        batch = []
        for idx, team in enumerate(teams, 1):
            batch.append((idx, team[0], team[1], team[2], team[3], team[4], team[5]))

        for row in batch:
            self.tree.insert("", "end", values=row)


if __name__ == "__main__":
    root = tk.Tk()
    app = TeamFinderGUI(root)
    root.mainloop()
