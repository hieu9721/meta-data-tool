# Google Photos Metadata Merger

Tool để ghi metadata từ Google Photos Takeout JSON vào file ảnh/video và tự động xóa file JSON sau khi hoàn thành.

## 📋 Mô tả

Khi tải ảnh/video từ Google Photos bằng Google Takeout, bạn sẽ nhận được:

- File media (ảnh/video)
- File JSON metadata (chứa thông tin ngày chụp, GPS, mô tả, người trong ảnh, v.v.)

Tool này tự động:

1. 🔍 Tìm tất cả file media trong thư mục
2. 📝 Đọc metadata từ file JSON tương ứng
3. ✍️ Ghi metadata vào file ảnh/video (EXIF/XMP)
4. 🗑️ Xóa file JSON sau khi hoàn thành

## 🛠️ Yêu cầu

- **Python 3.7+**
- **ExifTool** ([Download tại đây](https://exiftool.org/))

## 📦 Cài đặt

### 1. Cài đặt Python

Tải và cài Python từ [python.org](https://www.python.org/downloads/)

### 2. Tải ExifTool

```powershell
# Tải ExifTool
Invoke-WebRequest -Uri "https://exiftool.org/exiftool-12.70.zip" -OutFile "exiftool.zip"
Expand-Archive -Path "exiftool.zip" -DestinationPath "." -Force
Rename-Item "exiftool(-k).exe" "exiftool.exe"
Remove-Item "exiftool.zip"

# Kiểm tra
.\exiftool.exe -ver
```

### 3. Cấu trúc thư mục

```
D:\Projects\meta-data-tool\
├── exiftool.exe                              # ExifTool executable
├── google_photos_metadata_merger.py          # Script chính
├── process_remaining_json_improved.py        # Script xử lý file sót lại
├── debug_remaining_json.py                   # Script debug
└── GooglePhotos\                             # Thư mục chứa ảnh
    ├── 2012\
    │   ├── photo1.jpg
    │   ├── photo1.jpg.supplemental-metadata.json
    │   ├── photo2.jpg
    │   └── photo2.jpg.supplemental-metadata.json
    └── 2013\
        └── ...
```

## 🚀 Cách sử dụng

### Script 1: google_photos_metadata_merger.py (Script chính)

**Chức năng:**

- Tìm tất cả file ảnh/video trong thư mục
- Tìm file JSON tương ứng trong cùng thư mục
- Ghi metadata vào file media
- Xóa JSON sau khi thành công

**Cách chạy:**

```powershell
cd D:\Projects\meta-data-tool
python google_photos_metadata_merger.py
```

**Metadata được ghi:**

- ✅ Ngày giờ chụp (DateTimeOriginal, CreateDate)
- ✅ Tọa độ GPS (Latitude, Longitude, Altitude)
- ✅ Title
- ✅ Description
- ✅ Người trong ảnh (Keywords, PersonInImage)

**Lưu ý:**

- GPS (0, 0) sẽ bị bỏ qua (không hợp lệ)
- Title trùng với tên file sẽ bị bỏ qua
- Description có "Copy of" sẽ bị bỏ qua

---

### Script 2: process_remaining_json_improved.py (Xử lý file sót)

**Chức năng:**

- Xử lý các file JSON còn sót lại sau lần chạy đầu
- Hỗ trợ nhiều pattern phức tạp:
  - `photo.jpg.supplemental-metadata(N).json` → `photo(N).jpg`
  - `photo(N).jpg.supplemental-metadata.json` → `photo(N).jpg`
  - `photo.jpg.supplemental-metadata.json` → `photo.jpg`
- Tự động xóa JSON không có media tương ứng
- Tự động xóa JSON rỗng (không có metadata)

**Cách chạy:**

```powershell
python process_remaining_json_improved.py
```

**Tính năng đặc biệt:**

- ✅ Pattern matching linh hoạt cho file duplicate
- ✅ Bỏ qua metadata không hữu ích
- ✅ Tự động dọn dẹp JSON orphan

---

### Script 3: debug_remaining_json.py (Debug)

**Chức năng:**

- Kiểm tra 10 file JSON còn lại
- Hiển thị thông tin chi tiết:
  - Đường dẫn file
  - Media file tương ứng
  - Nội dung metadata
  - Test ghi ExifTool

**Cách chạy:**

```powershell
python debug_remaining_json.py
```

**Khi nào dùng:**

- Kiểm tra xem còn bao nhiêu JSON chưa xử lý
- Debug lỗi không tìm thấy media file
- Kiểm tra metadata có hợp lệ không

---

## 📊 Ví dụ output

### Script chính (google_photos_metadata_merger.py)

```
Google Photos Metadata Merger
============================================================
Directory: D:\Projects\meta-data-tool\GooglePhotos

This tool will:
1. Find all media files (photos/videos)
2. Look for .json or .supplemental-metadata.json files
3. Merge metadata into media files
4. DELETE JSON files after successful merge
============================================================

Continue? (yes/no): yes

Starting...

Scanning for media files...
Found 4732 media files

Testing JSON matching for first 10 files:
1. 2012\photo1.jpg
   ✓ JSON: photo1.jpg.supplemental-metadata.json
2. 2012\photo2.jpg
   ✓ JSON: photo2.jpg.supplemental-metadata.json
...

Continue processing all files? (yes/no): yes

Processing files...

→ 2012\photo1.jpg
  JSON: photo1.jpg.supplemental-metadata.json
  ✓ Updated
  ✓ Deleted JSON

[Progress: 50/4732]
...

============================================================
STATISTICS
============================================================
Total processed:     4732
✓ Updated:           4500
🗑 JSON deleted:      4500
⊘ Missing JSON:      200
○ Skipped (empty):   32
✗ Errors:            0
============================================================

Success rate: 95.1%
```

### Script xử lý file sót (process_remaining_json_improved.py)

```
Processing remaining JSON files...
======================================================================
Found 1933 JSON files

[Progress: 100/1933]
✓ 2021-02-28(1).jpg
✓ 2021-02-28(2).jpg
...

======================================================================
STATISTICS
======================================================================
✓ Success:               1850
🗑 Empty deleted:         50
🗑 No media (deleted):    30
✗ Bad JSON:              3
✗ ExifTool error:        0
======================================================================
Total JSON deleted:  1930/1933
======================================================================

Remaining JSON files: 3
```

## 🔧 Cấu hình

### Thay đổi đường dẫn thư mục

Mở file Python và sửa dòng:

```python
photos_dir = r"D:\Projects\meta-data-tool\GooglePhotos"
```

Thành đường dẫn của bạn:

```python
photos_dir = r"C:\Users\YourName\Pictures\GooglePhotos"
```

## ❓ Troubleshooting

### Lỗi: "exiftool not found"

**Giải pháp:** Đặt `exiftool.exe` vào một trong các vị trí:

- `D:\Projects\meta-data-tool\exiftool.exe`
- `C:\Windows\exiftool.exe`

### Lỗi: "File not found"

**Nguyên nhân:** Đường dẫn có ký tự đặc biệt hoặc khoảng trắng  
**Giải pháp:** Script đã xử lý, nếu vẫn lỗi thì rename thư mục

### Tỷ lệ thành công thấp

**Giải pháp:**

1. Chạy `debug_remaining_json.py` để xem file nào bị lỗi
2. Chạy `process_remaining_json_improved.py` để xử lý file sót

### JSON còn sót lại

**Kiểm tra:**

```powershell
Get-ChildItem "D:\Projects\meta-data-tool\GooglePhotos" -Filter *.json -Recurse | Measure-Object
```

**Xử lý:**

```powershell
python process_remaining_json_improved.py
```

## 📝 Pattern matching được hỗ trợ

| Pattern JSON                              | Media file tương ứng                    |
| ----------------------------------------- | --------------------------------------- |
| `photo.jpg.supplemental-metadata.json`    | `photo.jpg`                             |
| `photo.jpg.supplemental-metadata(1).json` | `photo(1).jpg`                          |
| `photo.jpg.supplemental-metadata(2).json` | `photo(2).jpg`                          |
| `photo(N).jpg.supplemental-metadata.json` | `photo(N).jpg`                          |
| `photo.jpg.json`                          | `photo.jpg`                             |
| `photo.json`                              | `photo.jpg` / `photo.png` / `photo.mp4` |

## ⚠️ Lưu ý quan trọng

1. **Backup trước khi chạy**: Tool sẽ xóa file JSON sau khi ghi metadata thành công
2. **Không chạy nhiều lần**: File JSON đã bị xóa sẽ không thể chạy lại
3. **Kiểm tra kết quả**: Dùng ExifTool hoặc photo viewer để xem metadata đã được ghi
4. **GPS (0,0) bị bỏ qua**: Đây là giá trị không hợp lệ (Null Island)

## 🔍 Kiểm tra metadata sau khi ghi

```powershell
# Xem tất cả metadata
.\exiftool.exe photo.jpg

# Xem chỉ date
.\exiftool.exe -DateTimeOriginal -CreateDate photo.jpg

# Xem GPS
.\exiftool.exe -GPS* photo.jpg

# Xem Keywords/People
.\exiftool.exe -Keywords -PersonInImage photo.jpg
```

## 📄 License

MIT License - Tự do sử dụng và chỉnh sửa

## 🤝 Đóng góp

Mọi đóng góp đều được chào đón! Tạo issue hoặc pull request.

---

**Tác giả:** TrHieu  
**Version:** 1.0.0  
**Ngày cập nhật:** 2025-02-07
