"""Data model and persistence for the Football Player Management System.

This module contains no input()/print() calls, so everything in it can be
unit-tested without a terminal.
"""

import json
import os
import shutil
import time
from dataclasses import asdict, dataclass, replace

MIN_AGE, MAX_AGE = 16, 60
MIN_JERSEY, MAX_JERSEY = 1, 99

# Fields that can be edited and sorted on (everything except the ID).
EDITABLE_FIELDS = (
    "name", "age", "position", "jersey_number", "goals", "assists", "appearances",
)


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def _check_int(label, value, minimum, maximum=None):
    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be a whole number.")
    if value < minimum:
        raise ValueError(f"{label} must be at least {minimum}.")
    if maximum is not None and value > maximum:
        raise ValueError(f"{label} must be at most {maximum}.")


def _check_text(label, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} cannot be empty.")


# ---------------------------------------------------------------------------
# Player
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Player:
    """A single football player. Validated on creation and immutable afterwards.

    To change a player, build a new one with dataclasses.replace() (which
    Team.update() does for you), so invalid data can never sneak in later.
    """

    id: int
    name: str
    age: int
    position: str
    jersey_number: int
    goals: int = 0
    assists: int = 0
    appearances: int = 0

    def __post_init__(self):
        _check_int("ID", self.id, 1)
        _check_text("Name", self.name)
        _check_int("Age", self.age, MIN_AGE, MAX_AGE)
        _check_text("Position", self.position)
        _check_int("Jersey number", self.jersey_number, MIN_JERSEY, MAX_JERSEY)
        _check_int("Goals", self.goals, 0)
        _check_int("Assists", self.assists, 0)
        _check_int("Appearances", self.appearances, 0)

        # Normalise whitespace (frozen dataclass, so use object.__setattr__).
        object.__setattr__(self, "name", self.name.strip())
        object.__setattr__(self, "position", self.position.strip())

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        """Build a Player from a dict (e.g. loaded from JSON). Raises ValueError if invalid."""
        if not isinstance(data, dict):
            raise ValueError("A player record must be an object.")
        try:
            return cls(**data)
        except TypeError as error:  # missing or unexpected keys
            raise ValueError(f"Invalid player record: {error}") from error


# ---------------------------------------------------------------------------
# Team
# ---------------------------------------------------------------------------

class Team:
    """A collection of players plus the rules that apply to the whole collection."""

    def __init__(self, players=None):
        self._players = []
        for player in players or []:
            self.add(player)

    def __len__(self):
        return len(self._players)

    @property
    def players(self):
        """A copy of the player list, so callers cannot modify it by accident."""
        return list(self._players)

    # --- create / read / update / delete -----------------------------------

    def next_id(self):
        return max((p.id for p in self._players), default=0) + 1

    def _check_jersey_free(self, jersey_number, ignore_id=None):
        for p in self._players:
            if p.jersey_number == jersey_number and p.id != ignore_id:
                raise ValueError(f"Jersey number {jersey_number} is already in use.")

    def add(self, player):
        if self.get(player.id) is not None:
            raise ValueError(f"Player ID {player.id} already exists.")
        self._check_jersey_free(player.jersey_number)
        self._players.append(player)

    def create_player(self, **fields):
        """Create a player with the next free ID, add it, and return it."""
        player = Player(id=self.next_id(), **fields)
        self.add(player)
        return player

    def get(self, player_id):
        for p in self._players:
            if p.id == player_id:
                return p
        return None

    def update(self, player_id, **changes):
        """Change one or more fields. Either all changes apply or none do."""
        player = self.get(player_id)
        if player is None:
            raise ValueError(f"No player with ID {player_id}.")

        unknown = set(changes) - set(EDITABLE_FIELDS)
        if unknown:
            raise ValueError(f"Cannot edit: {', '.join(sorted(unknown))}.")

        updated = replace(player, **changes)  # re-runs validation
        self._check_jersey_free(updated.jersey_number, ignore_id=player_id)
        self._players[self._players.index(player)] = updated
        return updated

    def remove(self, player_id):
        player = self.get(player_id)
        if player is None:
            raise ValueError(f"No player with ID {player_id}.")
        self._players.remove(player)
        return player

    # --- search / filter / sort --------------------------------------------

    def search(self, keyword):
        """Partial, case-insensitive match on name, or exact match on jersey number."""
        keyword = keyword.strip().lower()
        if not keyword:
            return []
        return [
            p for p in self._players
            if keyword in p.name.lower() or keyword == str(p.jersey_number)
        ]

    def filter(self, position=None, min_goals=None, min_assists=None,
               min_age=None, max_age=None):
        """Return players matching ALL of the given criteria (None = skip that one)."""
        result = self._players
        if position and position.strip():
            word = position.strip().lower()
            result = [p for p in result if word in p.position.lower()]
        if min_goals is not None:
            result = [p for p in result if p.goals >= min_goals]
        if min_assists is not None:
            result = [p for p in result if p.assists >= min_assists]
        if min_age is not None:
            result = [p for p in result if p.age >= min_age]
        if max_age is not None:
            result = [p for p in result if p.age <= max_age]
        return list(result)

    def sorted_by(self, field, descending=False):
        if field not in EDITABLE_FIELDS:
            raise ValueError(f"Cannot sort by '{field}'.")

        def key(player):
            value = getattr(player, field)
            return value.lower() if isinstance(value, str) else value

        return sorted(self._players, key=key, reverse=descending)

    # --- statistics --------------------------------------------------------

    def leaders(self, field):
        """Return (best_value, [players with that value]). Empty list if nobody has scored."""
        if not self._players:
            return 0, []
        best = max(getattr(p, field) for p in self._players)
        if best == 0:
            return 0, []
        return best, [p for p in self._players if getattr(p, field) == best]

    def statistics(self):
        """Team totals and leaders, or None if the team is empty."""
        if not self._players:
            return None
        total = len(self._players)
        return {
            "total_players": total,
            "average_age": sum(p.age for p in self._players) / total,
            "total_goals": sum(p.goals for p in self._players),
            "total_assists": sum(p.assists for p in self._players),
            "total_appearances": sum(p.appearances for p in self._players),
            "top_scorers": self.leaders("goals"),
            "top_assisters": self.leaders("assists"),
        }


# ---------------------------------------------------------------------------
# File persistence
# ---------------------------------------------------------------------------

def _backup_file(path):
    """Copy `path` to a timestamped .bak file. Returns the backup path, or None on failure."""
    backup_path = f"{path}.{time.strftime('%Y%m%d-%H%M%S')}.bak"
    try:
        shutil.copy(path, backup_path)
        return backup_path
    except OSError:
        return None


def load_team(path):
    """Load a Team from a JSON file.

    Returns (team, warnings). A damaged file is backed up first, so it is
    never silently overwritten by the next save.
    """
    warnings = []
    if not os.path.exists(path):
        return Team(), warnings

    def warn_and_backup(message):
        backup_path = _backup_file(path)
        if backup_path:
            warnings.append(f"{message} A copy of the file was saved to: {backup_path}")
        else:
            warnings.append(f"{message} (A backup could not be made.)")

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (ValueError, OSError):  # JSONDecodeError and UnicodeDecodeError are ValueErrors
        warn_and_backup("Could not read the data file. Starting with an empty team.")
        return Team(), warnings

    if not isinstance(data, list):
        warn_and_backup("The data file has an unexpected format. Starting with an empty team.")
        return Team(), warnings

    team = Team()
    skipped = 0
    for record in data:
        try:
            team.add(Player.from_dict(record))
        except ValueError:
            skipped += 1
    if skipped:
        warn_and_backup(f"{skipped} invalid or duplicate record(s) were skipped.")

    return team, warnings


def save_team(team, path):
    """Save the team safely: write a temp file first, then replace the real file.

    Raises OSError if the file cannot be written; the old file is left untouched.
    """
    temp_path = path + ".tmp"
    try:
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump([p.to_dict() for p in team.players], file, indent=4, ensure_ascii=False)
        os.replace(temp_path, path)
    except OSError:
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except OSError:
            pass
        raise