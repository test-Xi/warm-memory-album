import csv
import json
import os
import re
import shutil
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_VIDEOS = PROJECT_ROOT / "source" / "videos"
OUTPUT_VIDEOS = PROJECT_ROOT / "videos"
TMP_DIR = PROJECT_ROOT / ".tmp"
INVENTORY_JSON = TMP_DIR / "media_inventory.json"
REPORT_CSV = TMP_DIR / "video_build_report.csv"
REPORT_JSON = TMP_DIR / "video_build_report.json"
MEDIA_JS = PROJECT_ROOT / "media.js"

VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".m4v",
    ".avi",
    ".mkv",
    ".webm",
    ".3gp",
}

REPORT_FIELDS = [
    "index",
    "source_path",
    "output_path",
    "output_name",
    "status",
    "error",
]

NUMBERED_MP4_RE = re.compile(r"^\d{3}\.mp4$", re.IGNORECASE)


def main():
    ensure_required_paths()
    ensure_paths_are_inside_project()

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        print("FFmpeg ffmpeg command was not found.")
        print("Install FFmpeg or provide another local video tool before continuing.")
        return 1

    version_result = run_ffmpeg_version(ffmpeg)
    if version_result.returncode != 0:
        print("FFmpeg ffmpeg command could not run.")
        print(version_result.stderr.strip() or version_result.stdout.strip())
        return 1

    source_files = scan_source_videos()
    preserved_rows = report_preserved_non_generated_files()
    report_rows = list(preserved_rows)

    if not source_files:
        write_report(report_rows)
        print("No processable videos found in source/videos.")
        print_summary(0, 0, 0, len(preserved_rows))
        return 0

    successful_paths = []
    failed_count = 0

    for index, source_path in enumerate(source_files, start=1):
        output_name = f"{index:03d}.mp4"
        output_path = OUTPUT_VIDEOS / output_name
        temp_path = TMP_DIR / f"video_build_{index:03d}.mp4"

        result = convert_video(ffmpeg, source_path, temp_path)
        if result.returncode == 0 and temp_path.exists():
            os.replace(str(temp_path), str(output_path))
            successful_paths.append(as_project_path(output_path))
            report_rows.append(
                make_report_row(index, source_path, output_path, "converted", "")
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
    update_media_js_videos(successful_paths)
    print_summary(len(source_files), len(successful_paths), failed_count, len(preserved_rows))
    return 0


def ensure_required_paths():
    if not SOURCE_VIDEOS.exists():
        raise SystemExit("Missing source/videos. Please complete the earlier organization step first.")
    if not MEDIA_JS.exists():
        raise SystemExit("Missing media.js.")
    if not INVENTORY_JSON.exists():
        raise SystemExit("Missing .tmp/media_inventory.json. Please complete stage two first.")

    OUTPUT_VIDEOS.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)


def ensure_paths_are_inside_project():
    project_root = PROJECT_ROOT.resolve()
    paths = (
        SOURCE_VIDEOS,
        OUTPUT_VIDEOS,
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


def find_ffmpeg():
    return shutil.which("ffmpeg")


def run_ffmpeg_version(ffmpeg):
    return subprocess.run(
        [ffmpeg, "-version"],
        cwd=str(PROJECT_ROOT),
        env=build_safe_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def scan_source_videos():
    files = []
    for path in SOURCE_VIDEOS.rglob("*"):
        if path.is_symlink():
            continue
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS:
            files.append(path)
    return sorted(files, key=natural_sort_key)


def natural_sort_key(path):
    text = as_project_path(path).lower()
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", text)]


def report_preserved_non_generated_files():
    rows = []
    for path in sorted(OUTPUT_VIDEOS.iterdir(), key=natural_sort_key):
        if not path.is_file():
            continue
        if not NUMBERED_MP4_RE.match(path.name):
            rows.append(
                {
                    "index": "",
                    "source_path": "",
                    "output_path": as_project_path(path),
                    "output_name": path.name,
                    "status": "preserved_non_generated",
                    "error": "Non-numbered file in videos/ was preserved.",
                }
            )
    return rows


def convert_video(ffmpeg, source_path, temp_path):
    remove_file_if_exists(temp_path)
    scale_filter = (
        "scale=w='min(1280,iw)':h='min(1280,ih)':"
        "force_original_aspect_ratio=decrease:force_divisible_by=2"
    )
    command = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-i",
        str(source_path),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-vf",
        scale_filter,
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "24",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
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


def update_media_js_videos(successful_paths):
    old_text = MEDIA_JS.read_text(encoding="utf-8")
    new_videos_block = format_array("videos", successful_paths)
    pattern = r"^[ \t]*const\s+videos\s*=\s*\[.*?\]\s*;"

    new_text, count = re.subn(
        pattern,
        new_videos_block,
        old_text,
        count=1,
        flags=re.DOTALL | re.MULTILINE,
    )

    if count == 0:
        if not old_text.endswith("\n"):
            old_text += "\n"
        new_text = old_text + "\n" + new_videos_block + "\n"

    MEDIA_JS.write_text(new_text, encoding="utf-8")


def format_array(name, paths):
    if not paths:
        return f"const {name} = [];"

    lines = [f"const {name} = ["]
    for path in paths:
        lines.append(f'  "{path}",')
    lines.append("];")
    return "\n".join(lines)


def print_summary(found_count, success_count, failed_count, preserved_count):
    print("Video build complete.")
    print(f"Videos found: {found_count}")
    print(f"Converted: {success_count}")
    print(f"Failed: {failed_count}")
    print(f"Preserved non-generated files: {preserved_count}")
    print(f"Videos in media.js: {success_count}")
    print(f"CSV report: {as_project_path(REPORT_CSV)}")
    print(f"JSON report: {as_project_path(REPORT_JSON)}")


def clean_error(text):
    cleaned = " ".join((text or "Unknown error").split())
    return cleaned[-1200:]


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
