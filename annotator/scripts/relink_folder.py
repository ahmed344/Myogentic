"""Reconnect unreviewed stale IDs after a known folder rename within one source."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import load_settings
from backend.storage import Store


def relink_folder(store, source_id, previous, current):
    source = next((s for s in store.settings.sources if s.id == source_id), None)
    if source is None:
        raise ValueError("Unknown slide source")
    previous, current = Path(previous), Path(current)
    for folder in (previous, current):
        if folder.is_absolute() or ".." in folder.parts or not folder.parts:
            raise ValueError("Choose subfolders relative to the source")
    target = (source.path / current).resolve()
    if (source.path / previous).exists() or not target.is_relative_to(source.path) or not target.is_dir():
        raise ValueError("The old folder must be absent and the new folder present within the source")

    store.scan()
    with store.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        prefix = previous.as_posix() + "/"
        old_rows = db.execute("""SELECT * FROM slides WHERE source=? AND available=0
            AND substr(relative_path, 1, length(?))=?""", (source_id, prefix, prefix)).fetchall()
        if not old_rows:
            raise ValueError("No indexed slides found under the old folder")
        for old in old_rows:
            moved_path = current / Path(old["relative_path"]).relative_to(previous)
            moved = db.execute("""SELECT id FROM library_slides WHERE source=? AND relative_path=?
                AND available=1 AND size=? AND modified_ns=?""",
                (source_id, moved_path.as_posix(), old["size"], old["modified_ns"])).fetchone()
            if not moved:
                raise ValueError("A slide in the old folder has no matching file at the new location")
            if db.execute("SELECT 1 FROM revisions WHERE slide_id=? LIMIT 1", (old["id"],)).fetchone():
                raise ValueError("An old slide has saved reviews that require reconciliation")
            existing = store.canonical_id(db, old["id"])
            if existing not in (old["id"], moved["id"]):
                raise ValueError("An old slide is already linked to another file")
            db.execute("UPDATE slide_aliases SET slide_id=? WHERE slide_id=?", (moved["id"], old["id"]))
            db.execute("INSERT OR IGNORE INTO slide_aliases VALUES (?,?)", (old["id"], moved["id"]))
        return len(old_rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_id")
    parser.add_argument("previous_folder")
    parser.add_argument("current_folder")
    args = parser.parse_args()
    try:
        count = relink_folder(Store(load_settings()), args.source_id, args.previous_folder, args.current_folder)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Reconnected {count} slide IDs.")
