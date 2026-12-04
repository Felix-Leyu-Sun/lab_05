import json
import os
import shutil
import time
import unicodedata

# Store the data file next to this script, so it is the same file
# no matter which directory the program is launched from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "players.json")

REQUIRED_TEXT_FIELDS = ("name", "position")
REQUIRED_INT_FIELDS = ("id", "age", "jersey_number", "goals", "assists", "appearances")


# ---------------------------------------------------------------------------
# Display helpers (so Chinese names line up in the table)
# ---------------------------------------------------------------------------

def display_width(text):
    """Width of a string in terminal columns (CJK characters count as 2)."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def fit(text, width):
    """Cut text to fit within `width` columns, then pad with spaces to exactly `width`."""
    text = str(text)
    while display_width(text) > width - 1 and text:
        text = text[:-1]
    return text + " " * (width - display_width(text))


# ---------------------------------------------------------------------------
# Loading and saving
# ---------------------------------------------------------------------------

def is_valid_record(record):
    """Check that a loaded record has every required field with the right type."""
    if not isinstance(record, dict):
        return False
    for field in REQUIRED_TEXT_FIELDS:
        if not isinstance(record.get(field), str):
            return False
    for field in REQUIRED_INT_FIELDS:
        value = record.get(field)
        # bool is a subclass of int in Python, so exclude it explicitly
        if not isinstance(value, int) or isinstance(value, bool):
            return False
    return True


def backup_data_file():
    """Copy the current data file to a timestamped backup so it is never lost."""
    backup_path = f"{DATA_FILE}.{time.strftime('%Y%m%d-%H%M%S')}.bak"
    try:
        shutil.copy(DATA_FILE, backup_path)
        return backup_path
    except OSError:
        return None


def load_players():
    """Load player records from a JSON file, keeping a backup if it is damaged."""
    if not os.path.exists(DATA_FILE):
        return []

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError):
        backup_path = backup_data_file()
        if backup_path:
            print(f"Warning: Could not read the data file. A copy was saved to:\n  {backup_path}")
        else:
            print("Warning: Could not read the data file, and a backup could not be made.")
        print("Starting with an empty list.")
        return []

    if not isinstance(data, list):
        backup_path = backup_data_file()
        print("Warning: The data file has an unexpected format.")
        if backup_path:
            print(f"A copy was saved to:\n  {backup_path}")
        print("Starting with an empty list.")
        return []

    players = []
    seen_ids = set()
    skipped = 0
    for record in data:
        if is_valid_record(record) and record["id"] not in seen_ids:
            players.append(record)
            seen_ids.add(record["id"])
        else:
            skipped += 1

    if skipped:
        backup_path = backup_data_file()
        print(f"Warning: {skipped} invalid or duplicate record(s) were skipped.")
        if backup_path:
            print(f"The original file was backed up to:\n  {backup_path}")

    return players


def save_players(players):
    """Save player records safely: write a temp file first, then replace the real one."""
    temp_file = DATA_FILE + ".tmp"
    try:
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(players, file, indent=4, ensure_ascii=False)
        os.replace(temp_file, DATA_FILE)
        print("Player data saved successfully.")
        return True
    except OSError:
        print("Error: Unable to save player data.")
        try:
            if os.path.exists(temp_file):
                os.remove(temp_file)
        except OSError:
            pass
        return False


# ---------------------------------------------------------------------------
# Input helpers
# ---------------------------------------------------------------------------

def get_integer(prompt, minimum=0, maximum=None):
    """Read and validate an integer."""
    while True:
        try:
            value = int(input(prompt))
            if value < minimum:
                print(f"Please enter a number no smaller than {minimum}.")
            elif maximum is not None and value > maximum:
                print(f"Please enter a number no greater than {maximum}.")
            else:
                return value
        except ValueError:
            print("Invalid input. Please enter a whole number.")


def get_non_empty(prompt, field_label):
    """Read a non-empty string."""
    value = input(prompt).strip()
    while not value:
        print(f"{field_label} cannot be empty.")
        value = input(prompt).strip()
    return value


def get_new_jersey_number(players, ignore_id=None):
    """Ask for a jersey number until it is valid and not used by another player."""
    while True:
        number = get_integer("Enter jersey number (1-99): ", 1, 99)
        used = any(
            p["jersey_number"] == number and p["id"] != ignore_id
            for p in players
        )
        if used:
            print("This jersey number is already in use. Please try another one.")
        else:
            return number


def prompt_optional_int(label, current, minimum, maximum=None, taken_check=None):
    """
    Ask for an optional new integer value. Press Enter to keep the current value.
    Returns the new value, or `current` if the input is empty or invalid.
    """
    raw = input(f"{label} [{current}]: ").strip()
    if not raw:
        return current

    try:
        value = int(raw)
    except ValueError:
        print(f"Invalid {label.lower()}. Original value kept.")
        return current

    if value < minimum or (maximum is not None and value > maximum):
        print(f"Invalid {label.lower()}. Original value kept.")
        return current

    if taken_check is not None and taken_check(value):
        print(f"{label} {value} is already in use. Original value kept.")
        return current

    return value


# ---------------------------------------------------------------------------
# Player operations
# ---------------------------------------------------------------------------

def find_player_by_id(players, player_id):
    for player in players:
        if player["id"] == player_id:
            return player
    return None


def display_player(player):
    print("-" * 45)
    print(f"Player ID:       {player['id']}")
    print(f"Name:            {player['name']}")
    print(f"Age:             {player['age']}")
    print(f"Position:        {player['position']}")
    print(f"Jersey Number:   {player['jersey_number']}")
    print(f"Goals:           {player['goals']}")
    print(f"Assists:         {player['assists']}")
    print(f"Appearances:     {player['appearances']}")
    print("-" * 45)


def add_player(players):
    print("\n--- Add New Player ---")

    name = get_non_empty("Enter player name: ", "Name")
    age = get_integer("Enter age: ", 16, 60)
    position = get_non_empty(
        "Enter position (e.g. Goalkeeper, Defender, Midfielder, Forward): ", "Position"
    )
    jersey_number = get_new_jersey_number(players)
    goals = get_integer("Enter goals: ", 0)
    assists = get_integer("Enter assists: ", 0)
    appearances = get_integer("Enter appearances: ", 0)

    new_id = max((p["id"] for p in players), default=0) + 1
    player = {
        "id": new_id,
        "name": name,
        "age": age,
        "position": position,
        "jersey_number": jersey_number,
        "goals": goals,
        "assists": assists,
        "appearances": appearances,
    }

    players.append(player)
    print(f"\nPlayer '{name}' added successfully! (ID: {new_id})")


def view_players(players):
    print("\n--- All Players ---")
    if not players:
        print("No player records found.")
        return

    print(
        fit("ID", 5) + fit("Name", 20) + fit("Position", 16)
        + fit("No.", 6) + fit("Apps", 7) + fit("Goals", 7) + fit("Assists", 8)
    )
    print("-" * 69)
    for p in players:
        print(
            fit(p["id"], 5) + fit(p["name"], 20) + fit(p["position"], 16)
            + fit(p["jersey_number"], 6) + fit(p["appearances"], 7)
            + fit(p["goals"], 7) + fit(p["assists"], 8)
        )


def search_player(players):
    print("\n--- Search Player ---")
    keyword = input("Enter a player name or jersey number: ").strip().lower()

    if not keyword:
        print("Search keyword cannot be empty.")
        return

    results = [
        p for p in players
        if keyword in p["name"].lower()
        or keyword == str(p["jersey_number"])
    ]

    if not results:
        print("No matching player found.")
        return

    for player in results:
        display_player(player)


def update_player(players):
    print("\n--- Update Player Information ---")
    player_id = get_integer("Enter the Player ID to update: ", 1)
    player = find_player_by_id(players, player_id)

    if player is None:
        print("Player not found.")
        return

    display_player(player)
    print("Enter the new information. Press Enter to keep the current value.")

    name = input(f"Name [{player['name']}]: ").strip()
    if name:
        player["name"] = name

    player["age"] = prompt_optional_int("Age", player["age"], 16, 60)

    position = input(f"Position [{player['position']}]: ").strip()
    if position:
        player["position"] = position

    player["jersey_number"] = prompt_optional_int(
        "Jersey Number", player["jersey_number"], 1, 99,
        taken_check=lambda n: any(
            p["jersey_number"] == n and p["id"] != player_id for p in players
        ),
    )

    player["goals"] = prompt_optional_int("Goals", player["goals"], 0)
    player["assists"] = prompt_optional_int("Assists", player["assists"], 0)
    player["appearances"] = prompt_optional_int("Appearances", player["appearances"], 0)

    print("Player information updated successfully.")


def delete_player(players):
    print("\n--- Delete Player ---")
    player_id = get_integer("Enter the Player ID to delete: ", 1)
    player = find_player_by_id(players, player_id)

    if player is None:
        print("Player not found.")
        return

    display_player(player)
    confirm = input("Are you sure you want to delete this player? (y/n): ").strip().lower()
    if confirm == "y":
        players.remove(player)
        print("Player deleted successfully.")
    else:
        print("Deletion cancelled.")


def describe_leaders(players, field):
    """Return a text describing who leads in a stat, handling ties and all-zero cases."""
    best = max(p[field] for p in players)
    if best == 0:
        return "None yet"
    leaders = [p["name"] for p in players if p[field] == best]
    return f"{', '.join(leaders)} ({best})"


def team_statistics(players):
    print("\n--- Team Statistics ---")
    if not players:
        print("No player records available.")
        return

    total = len(players)
    total_goals = sum(p["goals"] for p in players)
    total_assists = sum(p["assists"] for p in players)
    total_appearances = sum(p["appearances"] for p in players)
    average_age = sum(p["age"] for p in players) / total

    print(f"Total Players:       {total}")
    print(f"Average Age:         {average_age:.1f}")
    print(f"Total Goals:         {total_goals}")
    print(f"Total Assists:       {total_assists}")
    print(f"Total Appearances:   {total_appearances}")
    print(f"Top Scorer:          {describe_leaders(players, 'goals')}")
    print(f"Top Assister:        {describe_leaders(players, 'assists')}")


# ---------------------------------------------------------------------------
# Menu and main loop
# ---------------------------------------------------------------------------

def show_menu():
    print("\n" + "=" * 48)
    print("       FOOTBALL PLAYER MANAGEMENT SYSTEM")
    print("=" * 48)
    print("       1. Add New Player")
    print("       2. View All Players")
    print("       3. Search Player")
    print("       4. Update Player Information")
    print("       5. Delete Player")
    print("       6. Display Team Statistics")
    print("       7. Save Data")
    print("       0. Exit")
    print("=" * 48)


def main():
    players = load_players()
    print("\nWelcome to the Football Player Management System!")

    try:
        while True:
            show_menu()
            choice = input("Please enter your choice: ").strip()

            if choice == "1":
                add_player(players)
            elif choice == "2":
                view_players(players)
            elif choice == "3":
                search_player(players)
            elif choice == "4":
                update_player(players)
            elif choice == "5":
                delete_player(players)
            elif choice == "6":
                team_statistics(players)
            elif choice == "7":
                save_players(players)
            elif choice == "0":
                break
            else:
                print("Invalid choice. Please enter a number from 0 to 7.")
    except (KeyboardInterrupt, EOFError):
        print("\n\nInterrupted. Saving your data before exit...")

    save_players(players)
    print("Thank you for using the system. Goodbye!")


if __name__ == "__main__":
    main()