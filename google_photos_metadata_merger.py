# google_photos_metadata_merger.py

import json
import os
from pathlib import Path
from datetime import datetime
import subprocess
import sys
from typing import Dict, Optional, List
import shutil
import re


class GooglePhotosMetadataMerger:
    def __init__(self, photos_dir: str):
        self.photos_dir = Path(photos_dir)
        self.exiftool_path = self.find_exiftool()

        # Statistics
        self.stats = {
            "processed": 0,
            "updated": 0,
            "skipped": 0,
            "errors": 0,
            "missing_json": 0,
            "json_deleted": 0,
        }

    def find_exiftool(self) -> str:
        """Tìm exiftool.exe"""
        if shutil.which("exiftool"):
            return "exiftool"

        common_paths = [
            r"D:\Projects\meta-data-tool\exiftool\exiftool.exe",
            r"D:\Projects\meta-data-tool\exiftool.exe",
            r"C:\Windows\exiftool.exe",
            r"C:\Program Files\exiftool\exiftool.exe",
            os.path.join(os.getcwd(), "exiftool.exe"),
        ]

        for path in common_paths:
            if os.path.exists(path):
                return path

        print("ERROR: exiftool not found!")
        print("Download from: https://exiftool.org/")
        sys.exit(1)

    def find_matching_json(self, media_file: Path) -> Optional[Path]:
        """Tìm file JSON trong cùng thư mục với media file"""
        media_name = media_file.name
        media_stem = media_file.stem
        media_dir = media_file.parent

        patterns = [
            f"{media_name}.supplemental-metadata.json",
            f"{media_stem}.supplemental-metadata.json",
            f"{media_name}.json",
            f"{media_stem}.json",
        ]

        # Thêm patterns với (N)
        for i in range(1, 100):
            patterns.extend(
                [
                    f"{media_name}({i}).supplemental-metadata.json",
                    f"{media_stem}({i}).supplemental-metadata.json",
                    f"{media_name}({i}).json",
                    f"{media_stem}({i}).json",
                ]
            )

        for pattern in patterns:
            json_file = media_dir / pattern
            if json_file.exists():
                return json_file

        # Regex search
        escaped_stem = re.escape(media_stem)
        pattern_regex = re.compile(
            rf"^{escaped_stem}(\(\d+\))?\.(supplemental-metadata\.)?json$",
            re.IGNORECASE,
        )

        for file in media_dir.iterdir():
            if file.is_file() and pattern_regex.match(file.name):
                return file

        return None

    def parse_timestamp(self, timestamp: str) -> Optional[str]:
        """Convert Unix timestamp to EXIF format"""
        try:
            if isinstance(timestamp, str):
                timestamp = int(timestamp)
            dt = datetime.fromtimestamp(timestamp)
            return dt.strftime("%Y:%m:%d %H:%M:%S")
        except:
            return None

    def read_json_metadata(self, json_file: Path) -> Optional[Dict]:
        """Đọc metadata từ file JSON"""
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"  ✗ Error reading JSON: {e}")
            return None

    def escape_exiftool_value(self, value: str) -> str:
        """Escape giá trị cho ExifTool command line"""
        # Replace special characters
        value = value.replace("\\", "\\\\")  # Backslash
        value = value.replace('"', '\\"')  # Quotes
        value = value.replace("$", "\\$")  # Dollar sign
        value = value.replace("`", "\\`")  # Backtick
        return value

    def update_media_metadata(self, media_file: Path, metadata: Dict) -> bool:
        """Ghi metadata vào file media bằng exiftool - KHÔNG dùng config file"""
        try:
            # Build command trực tiếp
            cmd = [self.exiftool_path, "-overwrite_original", "-charset", "utf8"]

            # Date/Time
            if "photoTakenTime" in metadata:
                timestamp = metadata["photoTakenTime"].get("timestamp")
                if timestamp:
                    date_time = self.parse_timestamp(timestamp)
                    if date_time:
                        cmd.append(f"-DateTimeOriginal={date_time}")
                        cmd.append(f"-CreateDate={date_time}")
                        cmd.append(f"-ModifyDate={date_time}")

            # GPS Location - BỎ QUA NẾU (0, 0)
            if "geoData" in metadata:
                geo = metadata["geoData"]
                if "latitude" in geo and "longitude" in geo:
                    try:
                        lat = float(geo["latitude"])
                        lon = float(geo["longitude"])

                        # Chỉ ghi GPS nếu không phải (0, 0)
                        if not (lat == 0.0 and lon == 0.0):
                            cmd.append(f"-GPSLatitude={abs(lat)}")
                            cmd.append(f'-GPSLatitudeRef={"N" if lat >= 0 else "S"}')
                            cmd.append(f"-GPSLongitude={abs(lon)}")
                            cmd.append(f'-GPSLongitudeRef={"E" if lon >= 0 else "W"}')

                            if "altitude" in geo:
                                alt = float(geo["altitude"])
                                if alt != 0.0:
                                    cmd.append(f"-GPSAltitude={abs(alt)}")
                                    cmd.append(
                                        f'-GPSAltitudeRef={"0" if alt >= 0 else "1"}'
                                    )
                    except (ValueError, TypeError):
                        pass

            # Title
            if "title" in metadata:
                title = (
                    str(metadata["title"]).replace("\n", " ").replace("\r", "").strip()
                )
                if title:
                    title = self.escape_exiftool_value(title)
                    cmd.append(f"-Title={title}")
                    cmd.append(f"-XMP:Title={title}")

            # Description
            if "description" in metadata:
                desc = (
                    str(metadata["description"])
                    .replace("\n", " ")
                    .replace("\r", "")
                    .strip()
                )
                if desc:
                    desc = self.escape_exiftool_value(desc)
                    cmd.append(f"-Description={desc}")
                    cmd.append(f"-ImageDescription={desc}")
                    cmd.append(f"-XMP:Description={desc}")

            # People (faces)
            if "people" in metadata:
                people = metadata["people"]
                if isinstance(people, list) and people:
                    names = ", ".join(
                        [p.get("name", "") for p in people if "name" in p]
                    )
                    if names:
                        names = self.escape_exiftool_value(names)
                        cmd.append(f"-XMP:PersonInImage={names}")
                        cmd.append(f"-Keywords+={names}")

            # Nếu không có metadata để ghi
            if len(cmd) <= 3:  # Chỉ có exiftool path và -overwrite_original và -charset
                return False

            # Thêm file path
            media_file_abs = str(media_file.resolve())
            cmd.append(media_file_abs)

            # Run exiftool
            result = subprocess.run(
                cmd, capture_output=True, text=True, encoding="utf-8", shell=False
            )

            if result.returncode == 0:
                return True
            else:
                error_msg = result.stderr.strip()
                if error_msg:
                    print(f"  ✗ ExifTool error: {error_msg}")
                    # Debug: in command nếu có lỗi
                    # print(f"  Debug CMD: {' '.join(cmd[:5])}...")
                return False

        except Exception as e:
            print(f"  ✗ Error updating metadata: {e}")
            import traceback

            traceback.print_exc()
            return False

    def delete_json_file(self, json_file: Path) -> bool:
        """Xóa file JSON sau khi merge thành công"""
        try:
            json_file.unlink()
            return True
        except Exception as e:
            print(f"  ⚠ Warning: Could not delete JSON file: {e}")
            return False

    def process_file(self, media_file: Path) -> None:
        """Xử lý một file media"""
        self.stats["processed"] += 1

        json_file = self.find_matching_json(media_file)

        if not json_file:
            self.stats["missing_json"] += 1
            return

        metadata = self.read_json_metadata(json_file)
        if not metadata:
            self.stats["errors"] += 1
            return

        has_metadata = any(
            [
                "photoTakenTime" in metadata,
                "geoData" in metadata
                and not (
                    metadata["geoData"].get("latitude") == 0.0
                    and metadata["geoData"].get("longitude") == 0.0
                ),
                "title" in metadata and str(metadata["title"]).strip(),
                "description" in metadata and str(metadata["description"]).strip(),
                "people" in metadata,
            ]
        )

        if not has_metadata:
            self.stats["skipped"] += 1
            if self.delete_json_file(json_file):
                self.stats["json_deleted"] += 1
            return

        relative_path = media_file.relative_to(self.photos_dir)
        print(f"→ {relative_path}")
        print(f"  JSON: {json_file.name}")

        if self.update_media_metadata(media_file, metadata):
            self.stats["updated"] += 1
            print(f"  ✓ Updated")

            if self.delete_json_file(json_file):
                self.stats["json_deleted"] += 1
                print(f"  ✓ Deleted JSON")
        else:
            self.stats["errors"] += 1

    def scan_media_files(self) -> list:
        """Quét tất cả file media"""
        print("Scanning for media files...")

        media_extensions = {
            ".jpg",
            ".jpeg",
            ".png",
            ".gif",
            ".bmp",
            ".webp",
            ".mp4",
            ".mov",
            ".avi",
            ".mkv",
            ".m4v",
            ".3gp",
            ".JPG",
            ".JPEG",
            ".PNG",
            ".GIF",
            ".BMP",
            ".WEBP",
            ".MP4",
            ".MOV",
            ".AVI",
            ".MKV",
            ".M4V",
            ".3GP",
        }

        media_files = []

        for root, dirs, files in os.walk(self.photos_dir):
            for file in files:
                file_path = Path(root) / file
                if file_path.suffix in media_extensions:
                    media_files.append(file_path)

        return media_files

    def process_all(self):
        """Xử lý tất cả file media"""
        print(f"Photos directory: {self.photos_dir}")
        print(f"ExifTool: {self.exiftool_path}")
        print("\n" + "=" * 60 + "\n")

        media_files = self.scan_media_files()
        total_files = len(media_files)

        print(f"Found {total_files} media files\n")

        if total_files == 0:
            print("No media files found!")
            return

        print("Testing JSON matching for first 10 files:")
        for i, file in enumerate(media_files[:10], 1):
            rel_path = file.relative_to(self.photos_dir)
            json_file = self.find_matching_json(file)

            print(f"{i}. {rel_path}")
            if json_file:
                print(f"   ✓ JSON: {json_file.name}")
            else:
                print(f"   ✗ JSON: NOT FOUND")

        if total_files > 10:
            print(f"\n... and {total_files - 10} more files")

        print()
        response = input("Continue processing all files? (yes/no): ")
        if response.lower() not in ["yes", "y"]:
            print("Cancelled.")
            return

        print("\nProcessing files...\n")

        for i, media_file in enumerate(media_files, 1):
            if i % 50 == 0:
                print(f"\n[Progress: {i}/{total_files}]")

            self.process_file(media_file)

        self.print_statistics()

    def print_statistics(self):
        """In thống kê"""
        print("\n" + "=" * 60)
        print("STATISTICS")
        print("=" * 60)
        print(f"Total processed:     {self.stats['processed']}")
        print(f"✓ Updated:           {self.stats['updated']}")
        print(f"🗑 JSON deleted:      {self.stats['json_deleted']}")
        print(f"⊘ Missing JSON:      {self.stats['missing_json']}")
        print(f"○ Skipped (empty):   {self.stats['skipped']}")
        print(f"✗ Errors:            {self.stats['errors']}")
        print("=" * 60)

        success_rate = (
            (self.stats["updated"] / self.stats["processed"] * 100)
            if self.stats["processed"] > 0
            else 0
        )
        print(f"\nSuccess rate: {success_rate:.1f}%")


def main():
    """Main function"""
    photos_dir = r"D:\Projects\meta-data-tool\GooglePhotos"

    if not os.path.exists(photos_dir):
        print(f"ERROR: Photos directory not found: {photos_dir}")
        return

    print("Google Photos Metadata Merger")
    print("=" * 60)
    print(f"Directory: {photos_dir}")
    print("\nThis tool will:")
    print("1. Find all media files (photos/videos)")
    print("2. Look for .json or .supplemental-metadata.json files")
    print("3. Merge metadata into media files")
    print("4. DELETE JSON files after successful merge")
    print("=" * 60)

    response = input(f"\nContinue? (yes/no): ")

    if response.lower() not in ["yes", "y"]:
        print("Cancelled.")
        return

    print("\nStarting...\n")

    merger = GooglePhotosMetadataMerger(photos_dir)
    merger.process_all()


if __name__ == "__main__":
    main()
