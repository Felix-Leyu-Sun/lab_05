"""Football Player Management System (console app).

All data rules live in models.py; this file only handles menus,
input and output.
"""

import os
import sys
import unicodedata

from models import (
    EDITABLE_FIELDS, MAX_AGE, MAX_JERSEY, MIN_AGE, MIN_JERSEY,
    load_team, save_team,
)

# Store the data file next to this script, so it is the same file
# no matter which directory the program is launched from.
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "players.json")


# ---------------------------------------------------------------------------
# Colours (ANSI). Disabled automatically when output is not a terminal
# or when the NO_COLOR environment variable is set.
# ---------------------------------------------------------------------------

USE_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
if USE_COLOR and os.name == "nt":
    os.system("")  # enables ANSI escape codes in the Windows console


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text


def ok(text):
    return paint(text, "32")      # green


def bad(text):
    return paint(text, "31")      # red


def note(text):
    return paint(text, "33")      # yellow


def heading(text):
    return paint(text, "1;36")    # bold cyan


def position_color(position, text):
    """Colour a table cell by position type."""
    lowered = position.lower()
    if "goal" in lowered:
        return paint(text, "33")  # yellow
    if "def" in lowered:
        return paint(text, "34")  # blue
    if "mid" in lowered:
        return paint(text, "32")  # green
    if "for" in lowered or "strik" in lowered or "wing" in lowered:
        return paint(text, "31")  # red
    return text


# ---------------------------------------------------------------------------
# Display helpers (CJK characters take two columns, so pad by display width)
# ---------------------------------------------------------------------------

def display_width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def fit(text, width):
    """Cut text to fit within `width` columns, then pad with spaces to exactly `width`."""
    text = str(text)
    while text and display_width(text) > width - 1:
        text = text[:-1]
    return text + " " * (width - display_width(text))


# (header, column width, attribute name)
TABLE_COLUMNS = (
    ("ID", 5, "id"), ("Name", 20, "name"), ("Position", 16, "position"),
    ("No.", 6, "jersey_number"), ("Age", 6, "age"), ("Apps", 7, "appearances"),
    ("Goals", 7, "goals"), ("Assists", 8, "assists"),
)
TABLE_WIDTH = sum(width for _, width, _ in TABLE_COLUMNS)


def print_table(players):
    header = "".join(fit(title, width) for title, width, _ in TABLE_COLUMNS)
    print(paint(header, "1;37;44"))
    for p in players:
        cells = []
        for _, width, attr in TABLE_COLUMNS:
            cell = fit(getattr(p, attr), width)
            if attr == "position":
                cell = position_color(p.position, cell)
            cells.append(cell)
        print("".join(cells))
    print("-" * TABLE_WIDTH)
    print(f"{len(players)} player(s)")


def display_player(player):
    print("-" * 45)
    print(f"Player ID:       {player.id}")
    print(f"Name:            {player.name}")
    print(f"Age:             {player.age}")
    print(f"Position:        {player.position}")
    print(f"Jersey Number:   {player.jersey_number}")
    print(f"Goals:           {player.goals}")
    print(f"Assists:         {player.assists}")
    print(f"Appearances:     {player.appearances}")
    print("-" * 45)


# ---------------------------------------------------------------------------
# Input helpers
# ---------------------------------------------------------------------------

def get_integer(prompt, minimum=0, maximum=None):
    """Read an integer, asking again until it is valid."""
    while True:
        try:
            value = int(input(prompt))
        except ValueError:
            print(bad("Invalid input. Please enter a whole number."))
            continue
        if value < minimum:
            print(bad(f"Please enter a number no smaller than {minimum}."))
        elif maximum is not None and value > maximum:
            print(bad(f"Please enter a number no greater than {maximum}."))
        else:
            return value


def get_optional_int(prompt, minimum=0):
    """Read an integer, or return None if the user just presses Enter."""
    while True:
        raw = input(prompt).strip()
        if not raw:
            return None
        try:
            value = int(raw)
        except ValueError:
            print(bad("Invalid input. Please enter a whole number or press Enter to skip."))
            continue
        if value < minimum:
            print(bad(f"Please enter a number no smaller than {minimum}."))
        else:
            return value


def get_non_empty(prompt, label):
    value = input(prompt).strip()
    while not value:
        print(bad(f"{label} cannot be empty."))
        value = input(prompt).strip()
    return value


def get_new_jersey_number(team):
    """Ask for a jersey number until it is valid and not already taken."""
    taken = {p.jersey_number for p in team.players}
    while True:
        number = get_integer(f"Enter jersey number ({MIN_JERSEY}-{MAX_JERSEY}): ",
                             MIN_JERSEY, MAX_JERSEY)
        if number in taken:
            print(bad("This jersey number is already in use. Please try another one."))
        else:
            return number


# ---------------------------------------------------------------------------
# Menu actions
# ---------------------------------------------------------------------------

def add_player(team):
    print(heading("\n--- Add New Player ---"))

    name = get_non_empty("Enter player name: ", "Name")
    age = get_integer("Enter age: ", MIN_AGE, MAX_AGE)
    position = get_non_empty(
        "Enter position (e.g. Goalkeeper, Defender, Midfielder, Forward): ", "Position"
    )
    jersey_number = get_new_jersey_number(team)
    goals = get_integer("Enter goals: ", 0)
    assists = get_integer("Enter assists: ", 0)
    appearances = get_integer("Enter appearances: ", 0)

    try:
        player = team.create_player(
            name=name, age=age, position=position, jersey_number=jersey_number,
            goals=goals, assists=assists, appearances=appearances,
        )
    except ValueError as error:  # should not happen after the checks above
        print(bad(f"Could not add player: {error}"))
        return
    print(ok(f"\nPlayer '{player.name}' added successfully! (ID: {player.id})"))


def view_players(team):
    print(heading("\n--- All Players ---"))
    if len(team) == 0:
        print("No player records found.")
        return
    print_table(team.players)


def search_player(team):
    print(heading("\n--- Search Player ---"))
    keyword = input("Enter part of a name, or a jersey number: ").strip()
    if not keyword:
        print(bad("Search keyword cannot be empty."))
        return

    results = team.search(keyword)
    if not results:
        print("No matching player found.")
        return
    print_table(results)


def filter_players(team):
    print(heading("\n--- Filter Players ---"))
    print("Leave a criterion empty to skip it.")

    position = input("Position contains: ").strip() or None
    min_goals = get_optional_int("Minimum goals: ")
    min_assists = get_optional_int("Minimum assists: ")
    min_age = get_optional_int("Minimum age: ")
    max_age = get_optional_int("Maximum age: ")

    if min_age is not None and max_age is not None and min_age > max_age:
        print(bad("Minimum age cannot be greater than maximum age."))
        return

    results = team.filter(position=position, min_goals=min_goals,
                          min_assists=min_assists, min_age=min_age, max_age=max_age)
    if not results:
        print("No players match those filters.")
        return
    print_table(results)


def sort_players(team):
    print(heading("\n--- Sort Players ---"))
    if len(team) == 0:
        print("No player records found.")
        return

    for number, field in enumerate(EDITABLE_FIELDS, start=1):
        print(f"  {number}. {field.replace('_', ' ').title()}")
    choice = get_integer("Sort by (number): ", 1, len(EDITABLE_FIELDS))
    field = EDITABLE_FIELDS[choice - 1]

    direction = input("Ascending or descending? (a/d) [a]: ").strip().lower()
    results = team.sorted_by(field, descending=(direction == "d"))
    print_table(results)


def update_player(team):
    print(heading("\n--- Update Player Information ---"))
    player_id = get_integer("Enter the Player ID to update: ", 1)
    player = team.get(player_id)

    if player is None:
        print("Player not found.")
        return

    display_player(player)
    print("Enter the new information. Press Enter to keep the current value.")

    # (field, label, is_number)
    prompts = (
        ("name", "Name", False), ("age", "Age", True), ("position", "Position", False),
        ("jersey_number", "Jersey Number", True), ("goals", "Goals", True),
        ("assists", "Assists", True), ("appearances", "Appearances", True),
    )
    for field, label, is_number in prompts:
        raw = input(f"{label} [{getattr(player, field)}]: ").strip()
        if not raw:
            continue

        value = raw
        if is_number:
            try:
                value = int(raw)
            except ValueError:
                print(bad(f"{label} must be a whole number. Original value kept."))
                continue

        try:
            player = team.update(player_id, **{field: value})
        except ValueError as error:
            print(bad(f"{error} Original value kept."))

    print(ok("Player information updated."))


def delete_player(team):
    print(heading("\n--- Delete Player ---"))
    player_id = get_integer("Enter the Player ID to delete: ", 1)
    player = team.get(player_id)

    if player is None:
        print("Player not found.")
        return

    display_player(player)
    confirm = input("Are you sure you want to delete this player? (y/n): ").strip().lower()
    if confirm == "y":
        team.remove(player_id)
        print(ok("Player deleted successfully."))
    else:
        print("Deletion cancelled.")


def describe_leaders(leaders):
    best, players = leaders
    if not players:
        return "None yet"
    return f"{', '.join(p.name for p in players)} ({best})"


def team_statistics(team):
    print(heading("\n--- Team Statistics ---"))
    stats = team.statistics()
    if stats is None:
        print("No player records available.")
        return

    print(f"Total Players:       {stats['total_players']}")
    print(f"Average Age:         {stats['average_age']:.1f}")
    print(f"Total Goals:         {stats['total_goals']}")
    print(f"Total Assists:       {stats['total_assists']}")
    print(f"Total Appearances:   {stats['total_appearances']}")
    print(f"Top Scorer:          {describe_leaders(stats['top_scorers'])}")
    print(f"Top Assister:        {describe_leaders(stats['top_assisters'])}")


def save_data(team):
    try:
        save_team(team, DATA_FILE)
        print(ok("Player data saved successfully."))
    except OSError:
        print(bad("Error: Unable to save player data."))


# ---------------------------------------------------------------------------
# Menu and main loop
# ---------------------------------------------------------------------------

MENU_ITEMS = (
    ("1", "Add New Player", add_player),
    ("2", "View All Players", view_players),
    ("3", "Search Player", search_player),
    ("4", "Filter Players", filter_players),
    ("5", "Sort Players", sort_players),
    ("6", "Update Player Information", update_player),
    ("7", "Delete Player", delete_player),
    ("8", "Display Team Statistics", team_statistics),
    ("9", "Save Data", save_data),
)
ACTIONS = {key: action for key, _, action in MENU_ITEMS}


def show_menu():
    print("\n" + heading("=" * 48))
    print(heading("       FOOTBALL PLAYER MANAGEMENT SYSTEM"))
    print(heading("=" * 48))
    for key, label, _ in MENU_ITEMS:
        print(f"       {key}. {label}")
    print("       0. Exit")
    print(heading("=" * 48))


def main():
    team, warnings = load_team(DATA_FILE)
    for message in warnings:
        print(note(f"Warning: {message}"))
    print("\nWelcome to the Football Player Management System!")

    try:
        while True:
            show_menu()
            choice = input("Please enter your choice: ").strip()

            if choice == "0":
                break
            action = ACTIONS.get(choice)
            if action is None:
                print(bad("Invalid choice. Please enter a number from 0 to 9."))
            else:
                action(team)
    except (KeyboardInterrupt, EOFError):
        print("\n\nInterrupted. Saving your data before exit...")

    save_data(team)
    print("Thank you for using the system. Goodbye!")


if __name__ == "__main__":
    main()