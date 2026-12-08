import json
import random
import tkinter as tk
from tkinter import ttk, messagebox
from main import find_valid_teams
from preprocess import (
    get_cached_active_team_ups,
    get_cached_teams,
    is_cache_valid,
    preprocess,
)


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
        active_team_ups = get_cached_active_team_ups()
        self.active_team_ups_by_team = {
            tuple(team): team_ups
            for team, team_ups in zip(self.all_teams, active_team_ups)
        }
        self.filtered_teams = self.all_teams
        self.root.config(cursor="")

        # Build UI
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)
        self.team_finder_tab = ttk.Frame(self.notebook)
        self.random_assignment_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.team_finder_tab, text="Team Finder")
        self.notebook.add(self.random_assignment_tab, text="Random Assignment")

        self._build_filter_frame(self.team_finder_tab)
        self._build_table(self.team_finder_tab)
        self._build_random_assignment_tab()

        # Populate table with all teams
        self._populate_table(self.filtered_teams)

    def _build_filter_frame(self, parent):
        """Build the top filter panel with Required/Excluded listboxes and Apply button."""
        filter_frame = ttk.LabelFrame(parent, text="Filters", padding=10)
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

    def _build_table(self, parent):
        """Build the scrollable results table using ttk.Treeview."""
        table_frame = ttk.Frame(parent)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        # Scrollbars
        v_scroll = ttk.Scrollbar(table_frame, orient="vertical")
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal")

        # Treeview
        hero_columns = (
            "Vanguard 1", "Vanguard 2", "Duelist 1",
            "Duelist 2", "Strategist 1", "Strategist 2",
        )
        columns = ("#",) + tuple(
            column
            for hero_column in hero_columns
            for column in (hero_column, f"{hero_column} Team-ups")
        )
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings",
            yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set
        )

        for col in columns:
            if col in hero_columns or col == "#":
                self.tree.heading(col, text=col, command=lambda c=col: self._sort_by_column(c))
            else:
                self.tree.heading(col, text=col)
            if col == "#":
                self.tree.column(col, width=55, anchor="center", stretch=False)
            elif col.endswith("Team-ups"):
                self.tree.column(col, width=170, anchor="center")
            else:
                self.tree.column(col, width=125, anchor="center")

        v_scroll.config(command=self.tree.yview)
        h_scroll.config(command=self.tree.xview)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

    def _build_random_assignment_tab(self):
        frame = ttk.Frame(self.random_assignment_tab, padding=10)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text="Choose a random valid team and assign one hero to each player.",
        ).pack(anchor="w", pady=(0, 10))
        ttk.Button(
            frame,
            text="Pick Random Team and Assign Players",
            command=self._pick_random_team,
        ).pack(anchor="w", pady=(0, 10))

        self.random_team_label = ttk.Label(frame, text="No team selected.")
        self.random_team_label.pack(anchor="w", pady=(0, 10))

        self.assignment_tree = ttk.Treeview(
            frame,
            columns=("Player", "Hero", "Active Team-ups"),
            show="headings",
            height=6,
        )
        self.assignment_tree.heading("Player", text="Player")
        self.assignment_tree.heading("Hero", text="Assigned Hero")
        self.assignment_tree.heading("Active Team-ups", text="Active Team-ups")
        self.assignment_tree.column("Player", width=140, anchor="center")
        self.assignment_tree.column("Hero", width=220, anchor="center")
        self.assignment_tree.column("Active Team-ups", width=260, anchor="center")
        self.assignment_tree.pack(anchor="w", fill="x")

    def _pick_random_team(self):
        if not self.all_teams:
            messagebox.showwarning("No Teams", "There are no valid teams to assign.")
            return

        team = random.choice(self.all_teams)
        assigned_heroes = random.sample(team, len(team))
        active_team_ups = dict(
            zip(team, self.active_team_ups_by_team[tuple(team)])
        )
        self.random_team_label.config(text=f"Selected team: {', '.join(team)}")

        for item in self.assignment_tree.get_children():
            self.assignment_tree.delete(item)
        for player_number, hero in enumerate(assigned_heroes, 1):
            self.assignment_tree.insert(
                "",
                "end",
                values=(
                    f"Player {player_number}",
                    hero,
                    ", ".join(active_team_ups[hero]) or "None",
                ),
            )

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

        hero_columns = (
            "Vanguard 1", "Vanguard 2", "Duelist 1",
            "Duelist 2", "Strategist 1", "Strategist 2",
        )

        # Sort filtered_teams by the hero name at col_index (0 is team #)
        if col == "#":
            # Sort by index (natural order)
            reverse = current_order == "asc"
            sorted_teams = list(self.filtered_teams)
            if reverse:
                sorted_teams.reverse()
        else:
            reverse = current_order == "asc"
            col_index = hero_columns.index(col)
            sorted_teams = sorted(
                self.filtered_teams,
                key=lambda t: t[col_index],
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
            active_team_ups = self.active_team_ups_by_team[tuple(team)]
            row = [idx]
            for hero, partners in zip(team, active_team_ups):
                row.extend((hero, ", ".join(partners) or "None"))
            batch.append(tuple(row))

        for row in batch:
            self.tree.insert("", "end", values=row)


if __name__ == "__main__":
    root = tk.Tk()
    app = TeamFinderGUI(root)
    root.mainloop()
