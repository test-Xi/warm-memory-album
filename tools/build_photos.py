import csv
import json
import os
import re
import shutil
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PHOTOS = PROJECT_ROOT / "source" / "photos"
OUTPUT_PHOTOS = PROJECT_ROOT / "photos"
TMP_DIR = PROJECT_ROOT / ".tmp"
INVENTORY_JSON = TMP_DIR / "media_inventory.json"
REPORT_CSV = TMP_DIR / "photo_build_report.csv"
REPORT_JSON = TMP_DIR / "photo_build_report.json"
MEDIA_JS = PROJECT_ROOT / "media.js"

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

MAGICK_CANDIDATES = [
    Path(r"D:\Software\ImageMagick-7.1.2-Q16-HDRI\magick.exe"),
    Path(r"C:\Program Files\ImageMagick-7.1.2-Q16-HDRI\magick.exe"),
    Path(r"C:\Program Files\ImageMagick-7.1.1-Q16-HDRI\magick.exe"),
]

REPORT_FIELDS = [
    "index",
    "source_path",
    "output_path",
    "output_name",
    "status",
    "error",
]

NUMBERED_WEBP_RE = re.compile(r"^\d{3}\.webp$", re.IGNORECASE)


def main():
    ensure_required_paths()
    ensure_paths_are_inside_project()

    magick = find_magick()
    if not magick:
        print("ImageMagick magick command was not found.")
        print("Install ImageMagick or provide another local image tool before continuing.")
        return 1

    version_result = run_magick_version(magick)
    if version_result.returncode != 0:
        print("ImageMagick magick command could not run.")
        print(version_result.stderr.strip() or version_result.stdout.strip())
        return 1

    source_files = scan_source_photos()
    preserved_rows = report_preserved_non_numbered_webp()
    report_rows = list(preserved_rows)

    if not source_files:
        write_report(report_rows)
        update_media_js([])
        print("No processable photos found in source/photos.")
        print_summary(0, 0, 0, len(preserved_rows))
        return 0

    successful_paths = []
    failed_count = 0

    for index, source_path in enumerate(source_files, start=1):
        output_name = f"{index:03d}.webp"
        output_path = OUTPUT_PHOTOS / output_name
        temp_path = TMP_DIR / f"photo_build_{index:03d}.webp"

        result = convert_photo(magick, source_path, temp_path)
        if result.returncode == 0 and temp_path.exists():
            os.replace(str(temp_path), str(output_path))
            successful_paths.append(as_project_path(output_path))
            report_rows.append(
                make_report_row(
                    index,
                    source_path,
                    output_path,
                    "converted",
                    "",
                )
            )
        else:
            failed_count += 1
            remove_file_if_exists(temp_path)
            report_rows.append(
                make_report_row(
                    index,
                    source_path,
                    output_path,
                    "failed",
                    clean_error(result.stderr or result.stdout),
                )
            )

    write_report(report_rows)
    update_media_js(successful_paths)
    print_summary(len(source_files), len(successful_paths), failed_count, len(preserved_rows))
    return 0


def ensure_required_paths():
    if not SOURCE_PHOTOS.exists():
        raise SystemExit("Missing source/photos. Please complete the earlier organization step first.")
    if not MEDIA_JS.exists():
        raise SystemExit("Missing media.js.")
    if not INVENTORY_JSON.exists():
        raise SystemExit("Missing .tmp/media_inventory.json. Please complete stage two first.")

    OUTPUT_PHOTOS.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)


def ensure_paths_are_inside_project():
    project_root = PROJECT_ROOT.resolve()
    paths = (
        SOURCE_PHOTOS,
        OUTPUT_PHOTOS,
        TMP_DIR,
        INVENTORY_JSON,
        REPORT_CSV,
        REPORT_JSON,
        MEDIA_JS,
    )
    for path in paths:
        resolved = path.resolve()
        try:
            resolved.relative_to(project_root)
        except ValueError as error:
            raise RuntimeError(f"Refusing to use path outside project: {resolved}") from error


def find_magick():
    found = shutil.which("magick")
    if found:
        return found

    for candidate in MAGICK_CANDIDATES:
        if candidate.exists():
            return str(candidate)

    return None


def run_magick_version(magick):
    return subprocess.run(
        [magick, "-version"],
        cwd=str(PROJECT_ROOT),
        env=build_safe_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def scan_source_photos():
    files = []
    for path in SOURCE_PHOTOS.rglob("*"):
        if path.is_symlink():
            continue
        if path.is_file() and path.suffix.lower() in PHOTO_EXTENSIONS:
            files.append(path)
    return sorted(files, key=natural_sort_key)


def natural_sort_key(path):
    text = as_project_path(path).lower()
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", text)]


def report_preserved_non_numbered_webp():
    rows = []
    for path in sorted(OUTPUT_PHOTOS.iterdir(), key=natural_sort_key):
        if not path.is_file():
            continue
        if path.suffix.lower() == ".webp" and not NUMBERED_WEBP_RE.match(path.name):
            rows.append(
                {
                    "index": "",
                    "source_path": "",
                    "output_path": as_project_path(path),
                    "output_name": path.name,
                    "status": "preserved_non_generated",
                    "error": "Non-numbered WebP file in photos/ was preserved.",
                }
            )
    return rows


def convert_photo(magick, source_path, temp_path):
    remove_file_if_exists(temp_path)
    command = [
        magick,
        str(source_path),
        "-auto-orient",
        "-resize",
        "2200x2200>",
        "-strip",
        "-quality",
        "82",
        str(temp_path),
    ]
    return subprocess.run(
        command,
        cwd=str(PROJECT_ROOT),
        env=build_safe_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def build_safe_env():
    env = os.environ.copy()
    temp_path = str(TMP_DIR)
    env["TMP"] = temp_path
    env["TEMP"] = temp_path
    env["TMPDIR"] = temp_path
    env["MAGICK_TEMPORARY_PATH"] = temp_path
    return env


def make_report_row(index, source_path, output_path, status, error):
    return {
        "index": index,
        "source_path": as_project_path(source_path),
        "output_path": as_project_path(output_path),
        "output_name": output_path.name,
        "status": status,
        "error": error,
    }


def write_report(rows):
    with REPORT_CSV.open("w", encoding="utf-8-sig", newline="") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=REPORT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    with REPORT_JSON.open("w", encoding="utf-8") as file_obj:
        json.dump(rows, file_obj, ensure_ascii=False, indent=2)
        file_obj.write("\n")


def update_media_js(successful_paths):
    old_text = MEDIA_JS.read_text(encoding="utf-8")
    videos_block = extract_videos_block(old_text)
    featured_paths = successful_paths[:12]

    new_text = (
        "// Featured large photo paths for the album homepage.\n"
        + format_array("featuredPhotos", featured_paths)
        + "\n\n"
        + "// Gallery photo paths for the photo wall.\n"
        + format_array("galleryPhotos", successful_paths)
        + "\n\n"
        + "// Video paths are kept unchanged until the video build stage.\n"
        + videos_block
        + "\n"
    )
    MEDIA_JS.write_text(new_text, encoding="utf-8")


def extract_videos_block(text):
    match = re.search(r"^[ \t]*const\s+videos\s*=\s*\[(.*?)\]\s*;", text, re.DOTALL | re.MULTILINE)
    if not match:
        return "const videos = [];"
    return "const videos = [" + match.group(1) + "];"


def format_array(name, paths):
    if not paths:
        return f"const {name} = [];"

    lines = [f"const {name} = ["]
    for path in paths:
        lines.append(f'  "{path}",')
    lines.append("];")
    return "\n".join(lines)


def print_summary(found_count, success_count, failed_count, preserved_count):
    print("Photo build complete.")
    print(f"Photos found: {found_count}")
    print(f"Converted: {success_count}")
    print(f"Failed: {failed_count}")
    print(f"Preserved non-numbered WebP files: {preserved_count}")
    print(f"Featured photos in media.js: {min(success_count, 12)}")
    print(f"Gallery photos in media.js: {success_count}")
    print(f"CSV report: {as_project_path(REPORT_CSV)}")
    print(f"JSON report: {as_project_path(REPORT_JSON)}")


def clean_error(text):
    return " ".join((text or "Unknown error").split())


def remove_file_if_exists(path):
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


def as_project_path(path):
    return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()


if __name__ == "__main__":
    raise SystemExit(main())
