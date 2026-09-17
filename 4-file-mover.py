#%%
import os
import shutil
import hashlib
import argparse
import csv
from datetime import datetime, timezone
import pandas as pd
# Remember to run sed -i 's/"""/"/g' all-music.csv in terminal before

MOVE_LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "move_log.csv")
MOVE_LOG_FIELDS = ["timestamp", "filename", "original_path", "destination_path", "genre", "content_hash", "status"]
DUPLICATES_FOLDER_NAME = "_Duplicates_Review"


def file_hash(file_path, chunk_size=1024 * 1024):
    """Computes the MD5 hash of a file's contents, used to detect duplicates
    regardless of filename."""
    hasher = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def index_existing_hashes(music_target_dir):
    """Hashes every file already organized under music_target_dir, so newly
    moved files can be checked against what's already there."""
    hashes = {}
    if not os.path.isdir(music_target_dir):
        return hashes
    for root, _, files in os.walk(music_target_dir):
        for name in files:
            path = os.path.join(root, name)
            try:
                hashes[file_hash(path)] = path
            except (OSError, IOError) as e:
                print(f"Warning: could not hash {path}: {e}")
    return hashes


def organize_music_by_genre(csv_file, music_target_dir, dry_run=False):
    """
    Organizes music files into genre-based folders based on a CSV file.

    Before moving a file, checks whether a file with identical content
    already exists anywhere under music_target_dir; if so, the duplicate is
    routed to a review folder instead of silently being copied a second
    time. Every move (or skip) is appended to move_log.csv, recording the
    exact original_path -> destination_path used, so it can be reliably
    undone later regardless of any later change to genre labels.

    Args:
        csv_file (str): Path to the CSV file containing music file and genre information.
        music_target_dir (str): The base directory where genre folders will be created and files copied.
        dry_run (bool): If True, only print what would happen without touching the filesystem.
    """
    try:
        df = pd.read_csv(csv_file)
    except FileNotFoundError:
        print(f"Error: CSV file not found at {csv_file}")
        return
    except pd.errors.EmptyDataError:
        print(f"Error: CSV file is empty: {csv_file}")
        return
    except pd.errors.ParserError:
        print(f"Error: Could not parse CSV file: {csv_file}.  Make sure it's a valid CSV.")
        return
    except Exception as e:
        print(f"An unexpected error occurred while reading the CSV: {e}")
        return

    if not dry_run and not os.path.exists(music_target_dir):
        os.makedirs(music_target_dir)

    seen_hashes = index_existing_hashes(music_target_dir)

    log_is_new = not os.path.isfile(MOVE_LOG_FILE)
    with open(MOVE_LOG_FILE, "a", newline="") as log_file:
        writer = csv.DictWriter(log_file, fieldnames=MOVE_LOG_FIELDS)
        if log_is_new:
            writer.writeheader()

        for _, row in df.iterrows():
            full_file_path = row["path"]
            genre = str(row["genre"])
            file_name = os.path.basename(full_file_path)

            if not os.path.isfile(full_file_path):
                print(f"Warning: File not found: {full_file_path}")
                writer.writerow(_log_row(file_name, full_file_path, "", genre, "", "source_missing"))
                continue

            try:
                content_hash = file_hash(full_file_path)
            except (OSError, IOError) as e:
                print(f"Error hashing {full_file_path}: {e}")
                writer.writerow(_log_row(file_name, full_file_path, "", genre, "", "hash_error"))
                continue

            existing_path = seen_hashes.get(content_hash)
            is_self = existing_path and os.path.abspath(existing_path) == os.path.abspath(full_file_path)
            if existing_path and not is_self:
                genre_target_dir = os.path.join(music_target_dir, DUPLICATES_FOLDER_NAME, genre)
                status = "duplicate_skipped"
                print(f"Duplicate of {existing_path} -> routing {file_name} to review folder")
            else:
                genre_target_dir = os.path.join(music_target_dir, genre)
                status = "moved"

            destination_file_path = os.path.join(genre_target_dir, file_name)

            if dry_run:
                print(f"[dry-run] Would move {full_file_path} -> {destination_file_path} ({status})")
                writer.writerow(_log_row(file_name, full_file_path, destination_file_path, genre, content_hash, f"dry_run_{status}"))
                continue

            if not os.path.exists(genre_target_dir):
                os.makedirs(genre_target_dir)

            try:
                shutil.move(full_file_path, destination_file_path)
                seen_hashes[content_hash] = destination_file_path
                print(f"Moved {file_name} to {genre_target_dir}")
                writer.writerow(_log_row(file_name, full_file_path, destination_file_path, genre, content_hash, status))
            except Exception as e:
                print(f"Error moving {file_name} to {genre_target_dir}: {e}")
                writer.writerow(_log_row(file_name, full_file_path, "", genre, content_hash, "error"))


def _log_row(filename, original_path, destination_path, genre, content_hash, status):
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "filename": filename,
        "original_path": original_path,
        "destination_path": destination_path,
        "genre": genre,
        "content_hash": content_hash,
        "status": status,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Move music files into genre folders.")
    parser.add_argument("--csv-file", default="all-music-new.csv", help="CSV with filename,path,genre columns.")
    parser.add_argument("--dry-run", action="store_true", help="Preview the moves without touching the filesystem.")
    args = parser.parse_args()

    MUSIC_TARGET_DIR = os.path.join(os.path.expanduser("~"), "Music")

    organize_music_by_genre(args.csv_file, MUSIC_TARGET_DIR, dry_run=args.dry_run)

# %%
