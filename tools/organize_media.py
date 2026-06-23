import csv
import json
import re
import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_ROOT = PROJECT_ROOT / "photos-original"
SOURCE_PHOTOS = PROJECT_ROOT / "source" / "photos"
SOURCE_VIDEOS = PROJECT_ROOT / "source" / "videos"
SOURCE_OTHERS = PROJECT_ROOT / "source" / "others"
TOOLS_DIR = PROJECT_ROOT / "tools"
TMP_DIR = PROJECT_ROOT / ".tmp"

CSV_INVENTORY = TMP_DIR / "media_inventory.csv"
JSON_INVENTORY = TMP_DIR / "media_inventory.json"

PHOTO_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".heic",
    ".heif",
    ".bmp",
    ".tif",
    ".tiff",
}

VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".m4v",
    ".avi",
    ".mkv",
    ".webm",
    ".3gp",
}

DESTINATIONS = {
    "photo": (SOURCE_PHOTOS, "photo"),
    "video": (SOURCE_VIDEOS, "video"),
    "other": (SOURCE_OTHERS, "other"),
}

CSV_FIELDS = [
    "type",
    "original_path",
    "copied_path",
    "original_name",
    "copied_name",
    "extension",
    "size_bytes",
    "status",
    "skip_reason",
]


def main():
    ensure_project_structure()
    ensure_paths_are_inside_project()

    previous_copies = load_previous_copies()
    used_numbers = collect_used_numbers()
    inventory = []
    counts = {"photo": 0, "video": 0, "other": 0}
    skipped = []

    source_files = scan_original_files()

    for source_path in source_files:
        media_type = classify_file(source_path)
        counts[media_type] += 1
        row = make_base_row(source_path, media_type)

        previous_copy = previous_copies.get(row["original_path"])
        if previous_copy and (PROJECT_ROOT / previous_copy).exists():
            copied_path = PROJECT_ROOT / previous_copy
            row.update(
                {
                    "copied_path": as_project_path(copied_path),
                    "copied_name": copied_path.name,
                    "status": "already_copied",
                    "skip_reason": "",
                }
            )
            inventory.append(row)
            continue

        destination_dir, prefix = DESTINATIONS[media_type]
        target_path = next_target_path(destination_dir, prefix, row["extension"], used_numbers[media_type])

        try:
            copy_without_overwrite(source_path, target_path)
            row.update(
                {
                    "copied_path": as_project_path(target_path),
                    "copied_name": target_path.name,
                    "status": "copied",
                    "skip_reason": "",
                }
            )
        except FileExistsError:
            row.update(
                {
                    "status": "skipped",
                    "skip_reason": "target already exists",
                }
            )
            skipped.append(row)
        except OSError as error:
            row.update(
                {
                    "status": "skipped",
                    "skip_reason": str(error),
                }
            )
            skipped.append(row)

        inventory.append(row)

    write_inventory(inventory)
    print_summary(counts, skipped)
    return 0


def ensure_project_structure():
    for directory in (
        ORIGINAL_ROOT,
        SOURCE_PHOTOS,
        SOURCE_VIDEOS,
        SOURCE_OTHERS,
        TOOLS_DIR,
        TMP_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)


def ensure_paths_are_inside_project():
    project_root = PROJECT_ROOT.resolve()
    for path in (
        ORIGINAL_ROOT,
        SOURCE_PHOTOS,
        SOURCE_VIDEOS,
        SOURCE_OTHERS,
        TOOLS_DIR,
        TMP_DIR,
        CSV_INVENTORY,
        JSON_INVENTORY,
    ):
        resolved = path.resolve()
        try:
            resolved.relative_to(project_root)
        except ValueError as error:
            raise RuntimeError(f"Refusing to use path outside project: {resolved}") from error


def load_previous_copies():
    if not JSON_INVENTORY.exists():
        return {}

    try:
        with JSON_INVENTORY.open("r", encoding="utf-8") as file_obj:
            rows = json.load(file_obj)
    except (OSError, json.JSONDecodeError):
        return {}

    copies = {}
    if not isinstance(rows, list):
        return copies

    for row in rows:
        if not isinstance(row, dict):
            continue
        original_path = row.get("original_path")
        copied_path = row.get("copied_path")
        if original_path and copied_path:
            copies[str(original_path)] = str(copied_path)
    return copies


def collect_used_numbers():
    return {
        "photo": collect_numbers_for(SOURCE_PHOTOS, "photo"),
        "video": collect_numbers_for(SOURCE_VIDEOS, "video"),
        "other": collect_numbers_for(SOURCE_OTHERS, "other"),
    }


def collect_numbers_for(directory, prefix):
    pattern = re.compile(rf"^{re.escape(prefix)}_(\d+)\.[^.]+$")
    numbers = set()

    for item in directory.iterdir():
        if not item.is_file():
            continue
        match = pattern.match(item.name)
        if match:
            numbers.add(int(match.group(1)))
    return numbers


def scan_original_files():
    if not ORIGINAL_ROOT.exists():
        return []

    files = []
    for path in ORIGINAL_ROOT.rglob("*"):
        if path.is_symlink():
            continue
        if path.is_file():
            files.append(path)
    return sorted(files, key=lambda item: as_project_path(item).lower())


def classify_file(path):
    extension = path.suffix.lower()
    if extension in PHOTO_EXTENSIONS:
        return "photo"
    if extension in VIDEO_EXTENSIONS:
        return "video"
    return "other"


def make_base_row(source_path, media_type):
    extension = source_path.suffix.lower()
    try:
        size_bytes = source_path.stat().st_size
    except OSError:
        size_bytes = ""

    return {
        "type": media_type,
        "original_path": as_project_path(source_path),
        "copied_path": "",
        "original_name": source_path.name,
        "copied_name": "",
        "extension": extension,
        "size_bytes": size_bytes,
        "status": "pending",
        "skip_reason": "",
    }


def next_target_path(destination_dir, prefix, extension, used_numbers):
    number = 1
    while number in used_numbers:
        number += 1

    while True:
        target_path = destination_dir / f"{prefix}_{number:03d}{extension}"
        if not target_path.exists():
            used_numbers.add(number)
            return target_path
        number += 1


def copy_without_overwrite(source_path, target_path):
    with source_path.open("rb") as source_file:
        with target_path.open("xb") as target_file:
            shutil.copyfileobj(source_file, target_file, length=1024 * 1024)
    try:
        shutil.copystat(source_path, target_path, follow_symlinks=False)
    except OSError:
        pass


def write_inventory(inventory):
    with CSV_INVENTORY.open("w", encoding="utf-8-sig", newline="") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(inventory)

    with JSON_INVENTORY.open("w", encoding="utf-8") as file_obj:
        json.dump(inventory, file_obj, ensure_ascii=False, indent=2)
        file_obj.write("\n")


def print_summary(counts, skipped):
    total = counts["photo"] + counts["video"] + counts["other"]
    print("Media organization complete.")
    print(f"Photos: {counts['photo']}")
    print(f"Videos: {counts['video']}")
    print(f"Others: {counts['other']}")
    print(f"Total files: {total}")
    print(f"Skipped files: {'yes' if skipped else 'no'}")
    print(f"CSV inventory: {as_project_path(CSV_INVENTORY)}")
    print(f"JSON inventory: {as_project_path(JSON_INVENTORY)}")


def as_project_path(path):
    return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()


if __name__ == "__main__":
    raise SystemExit(main())
