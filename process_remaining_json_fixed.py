# process_remaining_json_improved.py

import json
import os
from pathlib import Path
import subprocess
from datetime import datetime
import re
import shutil

photos_dir = Path(r"D:\Projects\meta-data-tool\GooglePhotos")

def find_exiftool():
    if shutil.which('exiftool'):
        return 'exiftool'
    
    paths = [
        r'D:\Projects\meta-data-tool\exiftool\exiftool.exe',
        r'D:\Projects\meta-data-tool\exiftool.exe',
        r'C:\Windows\exiftool.exe',
    ]
    
    for path in paths:
        if os.path.exists(path):
            return path
    
    print("ERROR: exiftool.exe not found!")
    exit(1)

exiftool_path = find_exiftool()
print(f"Using ExifTool: {exiftool_path}\n")

def find_media_for_json(json_file: Path) -> Path:
    """Tìm file media cho JSON file - improved matching"""
    json_name = json_file.name
    json_stem = json_file.stem
    parent_dir = json_file.parent
    
    # ===== Pattern 1: photo.jpg.supplemental-metadata(N).json -> photo(N).jpg =====
    match = re.match(r'(.+?)\.(\w+)\.supplemental-metadata\((\d+)\)', json_name, re.IGNORECASE)
    if match:
        base_name = match.group(1)   # photo
        ext = match.group(2)          # jpg
        number = match.group(3)       # N
        
        media_name = f"{base_name}({number}).{ext}"
        media_file = parent_dir / media_name
        if media_file.exists():
            return media_file
        
        # Thử cả uppercase
        media_name_upper = f"{base_name}({number}).{ext.upper()}"
        media_file_upper = parent_dir / media_name_upper
        if media_file_upper.exists():
            return media_file_upper
    
    # ===== Pattern 2: photo(N).jpg.supplemental-metadata.json -> photo(N).jpg =====
    match = re.match(r'(.+\(\d+\)\.\w+)\.supplemental-metadata\.json$', json_name, re.IGNORECASE)
    if match:
        media_name = match.group(1)
        media_file = parent_dir / media_name
        if media_file.exists():
            return media_file
    
    # ===== Pattern 3: photo.jpg.supplemental-metadata.json -> photo.jpg =====
    if json_stem.endswith('.supplemental-metadata'):
        media_name = json_stem.replace('.supplemental-metadata', '')
        media_file = parent_dir / media_name
        if media_file.exists():
            return media_file
    
    # ===== Pattern 4: photo.jpg.json(N) -> photo(N).jpg =====
    match = re.match(r'(.+?)\.(\w+)\.json\((\d+)\)', json_name, re.IGNORECASE)
    if match:
        base_name = match.group(1)
        ext = match.group(2)
        number = match.group(3)
        
        media_name = f"{base_name}({number}).{ext}"
        media_file = parent_dir / media_name
        if media_file.exists():
            return media_file
    
    # ===== Pattern 5: photo.jpg.json -> photo.jpg =====
    if '.' in json_stem and not json_stem.endswith('.supplemental-metadata'):
        media_name = json_stem
        media_file = parent_dir / media_name
        if media_file.exists():
            return media_file
    
    # ===== Pattern 6: Fallback - tìm file có tên tương tự =====
    # VD: 2021-02-28.jpg.supplemental-metadata(5).json -> tìm 2021-02-28*.jpg
    base_pattern = re.match(r'(.+?)\.(\w+)\..+', json_name, re.IGNORECASE)
    if base_pattern:
        base_name = base_pattern.group(1)
        ext = base_pattern.group(2)
        
        # Tìm tất cả file có pattern tương tự
        for file in parent_dir.iterdir():
            if file.is_file():
                # Match: base_name*.ext
                if file.name.lower().startswith(base_name.lower()) and file.suffix.lower() == f'.{ext.lower()}':
                    return file
    
    return None

def has_valid_metadata(metadata: dict) -> bool:
    """Kiểm tra JSON có metadata hợp lệ không"""
    # Có date
    has_date = 'photoTakenTime' in metadata and metadata['photoTakenTime'].get('timestamp')
    
    # Có GPS hợp lệ (không phải 0,0)
    has_gps = False
    if 'geoData' in metadata:
        geo = metadata['geoData']
        try:
            lat = float(geo.get('latitude', 0))
            lon = float(geo.get('longitude', 0))
            has_gps = not (lat == 0.0 and lon == 0.0)
        except:
            pass
    
    # Có title hoặc description không rỗng
    has_title = 'title' in metadata and str(metadata.get('title', '')).strip()
    has_desc = 'description' in metadata and str(metadata.get('description', '')).strip()
    
    # Có people
    has_people = 'people' in metadata and len(metadata.get('people', [])) > 0
    
    return has_date or has_gps or has_title or has_desc or has_people

def process_json(json_file: Path):
    """Xử lý một JSON file"""
    # Tìm media file
    media_file = find_media_for_json(json_file)
    
    if not media_file:
        # Xóa JSON không có media
        try:
            json_file.unlink()
            return True, 'no_media_deleted'
        except:
            return False, 'no_media'
    
    # Đọc metadata
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
    except Exception as e:
        return False, 'bad_json'
    
    # Kiểm tra có metadata hợp lệ không
    if not has_valid_metadata(metadata):
        try:
            json_file.unlink()
            return True, 'empty_deleted'
        except:
            return False, 'empty'
    
    # Build command
    cmd = [exiftool_path, '-overwrite_original', '-charset', 'utf8']
    
    # Date
    if 'photoTakenTime' in metadata:
        timestamp = metadata['photoTakenTime'].get('timestamp')
        if timestamp:
            try:
                dt = datetime.fromtimestamp(int(timestamp))
                date_str = dt.strftime('%Y:%m:%d %H:%M:%S')
                cmd.extend([
                    f'-DateTimeOriginal={date_str}',
                    f'-CreateDate={date_str}',
                    f'-ModifyDate={date_str}'
                ])
            except:
                pass
    
    # GPS (bỏ qua nếu 0,0)
    if 'geoData' in metadata:
        geo = metadata['geoData']
        try:
            lat = float(geo.get('latitude', 0))
            lon = float(geo.get('longitude', 0))
            
            if not (lat == 0.0 and lon == 0.0):
                cmd.extend([
                    f'-GPSLatitude={abs(lat)}',
                    f'-GPSLatitudeRef={"N" if lat >= 0 else "S"}',
                    f'-GPSLongitude={abs(lon)}',
                    f'-GPSLongitudeRef={"E" if lon >= 0 else "W"}'
                ])
                
                if 'altitude' in geo:
                    alt = float(geo.get('altitude', 0))
                    if alt != 0.0:
                        cmd.extend([
                            f'-GPSAltitude={abs(alt)}',
                            f'-GPSAltitudeRef={"0" if alt >= 0 else "1"}'
                        ])
        except:
            pass
    
    # Title
    if 'title' in metadata:
        title = str(metadata['title']).strip()
        if title and title != media_file.name:  # Bỏ qua nếu title = filename
            title = title.replace('\\', '\\\\').replace('"', '\\"')
            cmd.append(f'-Title={title}')
    
    # Description (bỏ qua description có "Copy of")
    if 'description' in metadata:
        desc = str(metadata['description']).strip()
        # Bỏ qua description rỗng hoặc chỉ chứa "Copy of"
        if desc and not desc.startswith('Copy of'):
            desc = desc.replace('\\', '\\\\').replace('"', '\\"')
            cmd.append(f'-Description={desc}')
    
    # People
    if 'people' in metadata:
        people = metadata['people']
        if isinstance(people, list):
            names = ', '.join([p.get('name', '') for p in people if 'name' in p])
            if names:
                names = names.replace('\\', '\\\\').replace('"', '\\"')
                cmd.append(f'-Keywords+={names}')
    
    # Nếu không có gì để ghi
    if len(cmd) <= 3:
        try:
            json_file.unlink()
            return True, 'empty_deleted'
        except:
            return False, 'empty'
    
    # Add file
    cmd.append(str(media_file.resolve()))
    
    # Run
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, shell=False)
        
        if result.returncode == 0:
            print(f"✓ {media_file.name}")
            try:
                json_file.unlink()
                return True, 'success'
            except:
                return True, 'success_no_delete'
        else:
            error = result.stderr.strip()[:60]
            print(f"✗ {media_file.name}: {error}")
            return False, 'exiftool_error'
    except Exception as e:
        return False, 'subprocess_error'

# Main
print("Processing remaining JSON files...")
print("="*70)

json_files = list(photos_dir.rglob('*.json'))
print(f"Found {len(json_files)} JSON files\n")

stats = {
    'success': 0,
    'no_media_deleted': 0,
    'empty_deleted': 0,
    'bad_json': 0,
    'exiftool_error': 0,
    'subprocess_error': 0,
    'no_media': 0,
    'empty': 0,
    'success_no_delete': 0
}

for i, json_file in enumerate(json_files, 1):
    if i % 100 == 0:
        print(f"\n[Progress: {i}/{len(json_files)}]")
    
    success, reason = process_json(json_file)
    stats[reason] = stats.get(reason, 0) + 1

print(f"\n{'='*70}")
print("STATISTICS")
print('='*70)
print(f"✓ Success:               {stats['success']}")
print(f"🗑 Empty deleted:         {stats['empty_deleted']}")
print(f"🗑 No media (deleted):    {stats['no_media_deleted']}")
print(f"✗ Bad JSON:              {stats['bad_json']}")
print(f"✗ ExifTool error:        {stats['exiftool_error']}")
print(f"✗ Subprocess error:      {stats['subprocess_error']}")
print('='*70)
total_deleted = stats['success'] + stats['empty_deleted'] + stats['no_media_deleted']
print(f"Total JSON deleted:  {total_deleted}/{len(json_files)}")
print('='*70)

# Kiểm tra JSON còn lại
remaining = list(photos_dir.rglob('*.json'))
print(f"\nRemaining JSON files: {len(remaining)}")