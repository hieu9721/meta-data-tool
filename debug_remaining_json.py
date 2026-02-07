# debug_remaining_json.py

import json
import os
from pathlib import Path
import subprocess

photos_dir = Path(r"D:\Projects\meta-data-tool\GooglePhotos")
exiftool_path = r"D:\Projects\meta-data-tool\exiftool.exe"

# Tìm tất cả file JSON còn lại
json_files = list(photos_dir.rglob("*.json"))

print(f"Found {len(json_files)} remaining JSON files\n")
print("=" * 70)

# Kiểm tra 10 file đầu tiên
for i, json_file in enumerate(json_files[:10], 1):
    print(f"\n{i}. JSON: {json_file.name}")
    print(f"   Path: {json_file.parent}")

    # Tìm file media tương ứng
    json_stem = json_file.stem

    # Loại bỏ .supplemental-metadata nếu có
    if json_stem.endswith(".supplemental-metadata"):
        media_name = json_stem.replace(".supplemental-metadata", "")
    else:
        # Loại bỏ extension của media file trong tên JSON
        # VD: photo.jpg.json -> photo.jpg
        parts = json_stem.split(".")
        if len(parts) > 1:
            media_name = ".".join(parts[:-1]) if parts[-1] != json_stem else json_stem
        else:
            media_name = json_stem

    print(f"   Looking for media: {media_name}")

    # Tìm file media
    possible_media = []
    for ext in [
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".mp4",
        ".mov",
        ".JPG",
        ".JPEG",
        ".PNG",
        ".MP4",
    ]:
        media_file = json_file.parent / (media_name + ext)
        if media_file.exists():
            possible_media.append(media_file)

    if possible_media:
        media_file = possible_media[0]
        print(f"   ✓ Found media: {media_file.name}")

        # Đọc JSON
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                metadata = json.load(f)

            print(f"   JSON keys: {list(metadata.keys())}")

            # Kiểm tra metadata
            has_date = "photoTakenTime" in metadata
            has_gps = "geoData" in metadata and not (
                metadata["geoData"].get("latitude") == 0.0
                and metadata["geoData"].get("longitude") == 0.0
            )
            has_title = "title" in metadata and str(metadata["title"]).strip()
            has_people = "people" in metadata

            print(f"   Has date: {has_date}")
            print(f"   Has GPS: {has_gps}")
            print(f"   Has title: {has_title}")
            print(f"   Has people: {has_people}")

            # Test ghi metadata
            if has_date:
                timestamp = metadata["photoTakenTime"].get("timestamp")
                from datetime import datetime

                dt = datetime.fromtimestamp(int(timestamp))
                date_str = dt.strftime("%Y:%m:%d %H:%M:%S")

                print(f"\n   Testing ExifTool write...")
                cmd = [
                    exiftool_path,
                    "-overwrite_original",
                    f"-DateTimeOriginal={date_str}",
                    str(media_file.resolve()),
                ]

                result = subprocess.run(cmd, capture_output=True, text=True)

                if result.returncode == 0:
                    print(f"   ✓ ExifTool SUCCESS")
                else:
                    print(f"   ✗ ExifTool FAILED: {result.stderr.strip()}")
                    print(f"   Command: {' '.join(cmd)}")

        except Exception as e:
            print(f"   ✗ Error: {e}")
    else:
        print(f"   ✗ No media file found!")

        # List tất cả file trong thư mục
        print(f"   Files in directory:")
        for f in json_file.parent.iterdir():
            if f.is_file() and not f.name.endswith(".json"):
                print(f"     - {f.name}")

print("\n" + "=" * 70)
print(f"\nTotal remaining JSON files: {len(json_files)}")
