#%%
import os
import shutil
import csv
import argparse

MOVE_LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "move_log.csv")


def reverse_organize_music(move_log_file=MOVE_LOG_FILE, dry_run=False):
    """
    Moves music files back to their original locations, using the log
    written by 4-file-mover.py (destination_path -> original_path).

    This reads the exact paths recorded at move time, rather than
    recomputing the genre folder from a CSV that may use different genre
    labels than the ones actually used for the move (which is what made the
    previous version of this script silently fail).

    Args:
        move_log_file (str): Path to the move log CSV written by 4-file-mover.py.
        dry_run (bool): If True, only print what would happen without touching the filesystem.
    """
    if not os.path.isfile(move_log_file):
        print(f"Error: move log not found at {move_log_file}. Nothing to undo.")
        return

    with open(move_log_file, newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print(f"Move log {move_log_file} is empty. Nothing to undo.")
        return

    # Undo most recent moves first.
    for row in reversed(rows):
        if row.get("status") not in ("moved", "duplicate_skipped", "moved_reconstructed"):
            continue

        destination_path = row["destination_path"]
        original_path = row["original_path"]

        if not destination_path or not original_path:
            continue

        if dry_run:
            print(f"[dry-run] Would move {destination_path} back to {original_path}")
            continue

        try:
            os.makedirs(os.path.dirname(original_path), exist_ok=True)
            shutil.move(destination_path, original_path)
            print(f"Moved {os.path.basename(destination_path)} back to {original_path}")
        except FileNotFoundError:
            print(f"Warning: File not found: {destination_path}")
        except Exception as e:
            print(f"Error moving {destination_path} back to {original_path}: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Undo moves recorded in move_log.csv (written by 4-file-mover.py).")
    parser.add_argument("--move-log", default=MOVE_LOG_FILE, help="Path to the move log CSV.")
    parser.add_argument("--dry-run", action="store_true", help="Preview the moves without touching the filesystem.")
    args = parser.parse_args()

    reverse_organize_music(args.move_log, dry_run=args.dry_run)

# %%
