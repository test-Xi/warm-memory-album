import json
import os
import shutil
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PHOTOS = PROJECT_ROOT / "source" / "photos"
OUTPUT_PHOTOS = PROJECT_ROOT / "photos"
TMP_DIR = PROJECT_ROOT / ".tmp"
REPORT_JSON = TMP_DIR / "add_story_photos_report.json"

MAGICK_CANDIDATES = [
    Path(r"D:\Software\ImageMagick-7.1.2-Q16-HDRI\magick.exe"),
]

STORY_PHOTOS = [
    {
        "original_name": "shirt.HEIC",
        "source_name": "shirt.HEIC",
        "output_name": "066.webp",
    },
    {
        "original_name": "shirt_G&W.HEIC",
        "source_name": "shirt_G&W.HEIC",
        "output_name": "067.webp",
    },
    {
        "original_name": "dou.HEIC",
        "source_name": "dou.HEIC",
        "output_name": "068.webp",
    },
    {
        "original_name": "money.PNG",
        "source_name": "money.PNG",
        "output_name": "069.webp",
    },
]


def main():
    ensure_paths()
    magick = find_magick()
    if not magick:
        print("ImageMagick was not found. Please make magick available locally before continuing.")
        return 1

    version = subprocess.run(
        [magick, "-version"],
        cwd=str(PROJECT_ROOT),
        env=build_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if version.returncode != 0:
        print("ImageMagick could not run.")
        print((version.stderr or version.stdout).strip())
        return 1

    rows = []
    missing = []
    for item in STORY_PHOTOS:
        found = find_project_file(item["original_name"])
        if not found:
            missing.append(item["original_name"])
            rows.append(
                {
                    "name": item["original_name"],
                    "status": "missing",
                    "original_path": "",
                    "source_path": "",
                    "output_path": "",
                    "error": "file not found in project",
                }
            )
            continue

        source_path = SOURCE_PHOTOS / item["source_name"]
        copy_status = "already_in_source"
        if not source_path.exists():
            with found.open("rb") as src, source_path.open("xb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
            try:
                shutil.copystat(found, source_path, follow_symlinks=False)
            except OSError:
                pass
            copy_status = "copied_to_source"

        output_path = OUTPUT_PHOTOS / item["output_name"]
        temp_path = TMP_DIR / ("add_story_" + item["output_name"])
        remove_if_exists(temp_path)

        result = subprocess.run(
            [
                magick,
                str(source_path),
                "-auto-orient",
                "-resize",
                "2200x2200>",
                "-strip",
                "-quality",
                "82",
                str(temp_path),
            ],
            cwd=str(PROJECT_ROOT),
            env=build_env(),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        if result.returncode == 0 and temp_path.exists():
            os.replace(str(temp_path), str(output_path))
            status = "converted"
            error = ""
        else:
            remove_if_exists(temp_path)
            status = "failed"
            error = " ".join((result.stderr or result.stdout or "unknown error").split())

        rows.append(
            {
                "name": item["original_name"],
                "status": status,
                "copy_status": copy_status,
                "original_path": as_project_path(found),
                "source_path": as_project_path(source_path),
                "output_path": as_project_path(output_path),
                "error": error,
            }
        )

    REPORT_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if missing:
        print("Missing files: " + ", ".join(missing))
        return 1

    converted = sum(1 for row in rows if row["status"] == "converted")
    print("Story photo build complete.")
    print(f"Converted: {converted} / {len(STORY_PHOTOS)}")
    print(f"Report: {as_project_path(REPORT_JSON)}")
    return 0 if converted == len(STORY_PHOTOS) else 1


def ensure_paths():
    for path in (SOURCE_PHOTOS, OUTPUT_PHOTOS, TMP_DIR):
        path.mkdir(parents=True, exist_ok=True)


def find_magick():
    found = shutil.which("magick")
    if found:
        return found
    for candidate in MAGICK_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    return None


def find_project_file(name):
    matches = []
    for path in PROJECT_ROOT.rglob("*"):
        if path.is_file() and path.name == name:
            matches.append(path)
    if not matches:
        return None
    matches.sort(key=lambda item: (0 if "source/photos" in as_project_path(item) else 1, as_project_path(item).lower()))
    return matches[0]


def build_env():
    env = os.environ.copy()
    tmp = str(TMP_DIR)
    env["TMP"] = tmp
    env["TEMP"] = tmp
    env["TMPDIR"] = tmp
    env["MAGICK_TEMPORARY_PATH"] = tmp
    return env


def remove_if_exists(path):
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


def as_project_path(path):
    return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()


if __name__ == "__main__":
    raise SystemExit(main())
