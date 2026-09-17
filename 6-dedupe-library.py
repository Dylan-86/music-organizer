#%%
import os
import shutil
import hashlib
import csv
import argparse

DUPLICATES_FOLDER_NAME = "_Duplicates_Review"


def file_hash(file_path, chunk_size=1024 * 1024):
    hasher = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def find_and_review_duplicates(music_dir, report_file="duplicates_report.csv", dry_run=False):
    """
    Scans music_dir for .mp3 files with identical content (by hash) living
    in different folders (e.g. the same song filed under two different
    genres because it was classified differently in two separate runs).

    The first copy found is kept in place; every other copy is moved into
    <music_dir>/_Duplicates_Review/ for manual review instead of being
    deleted, so nothing is lost. A CSV report of what was kept vs. moved is
    always written.

    Args:
        music_dir (str): Root of the organized music library to scan.
        report_file (str): Where to write the kept/moved report.
        dry_run (bool): If True, only report what would happen without touching the filesystem.
    """
    hashes = {}
    duplicates = []

    for root, dirs, files in os.walk(music_dir):
        dirs[:] = [d for d in dirs if d != DUPLICATES_FOLDER_NAME]
        for name in files:
            if not name.lower().endswith(".mp3"):
                continue
            path = os.path.join(root, name)
            try:
                h = file_hash(path)
            except (OSError, IOError) as e:
                print(f"Warning: could not hash {path}: {e}")
                continue
            if h in hashes:
                duplicates.append((h, hashes[h], path))
            else:
                hashes[h] = path

    if not duplicates:
        print("No duplicates found.")
        return

    review_dir = os.path.join(music_dir, DUPLICATES_FOLDER_NAME)
    with open(report_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["content_hash", "kept_path", "moved_duplicate_from", "moved_duplicate_to"])
        for h, kept_path, dup_path in duplicates:
            dest = os.path.join(review_dir, os.path.basename(dup_path))
            if dry_run:
                print(f"[dry-run] Would move duplicate {dup_path} -> {dest} (kept: {kept_path})")
            else:
                os.makedirs(review_dir, exist_ok=True)
                if os.path.exists(dest):
                    base, ext = os.path.splitext(dest)
                    dest = f"{base}__{h[:8]}{ext}"
                shutil.move(dup_path, dest)
                print(f"Moved duplicate {dup_path} -> {dest} (kept: {kept_path})")
            writer.writerow([h, kept_path, dup_path, dest])

    print(f"Found {len(duplicates)} duplicate(s). Report written to {report_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Find and quarantine duplicate mp3 files in a music library.")
    parser.add_argument("--music-dir", default=os.path.join(os.path.expanduser("~"), "Music"))
    parser.add_argument("--report-file", default="duplicates_report.csv")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    find_and_review_duplicates(args.music_dir, args.report_file, dry_run=args.dry_run)

# %%
