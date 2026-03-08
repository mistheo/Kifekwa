# Image Management System

This document describes FastForgeV2's comprehensive image management system, including upload, processing, optimization, and avatar generation.

## Table of Contents

- [Overview](#overview)
- [File Upload System](#file-upload-system)
- [Image Processing](#image-processing)
- [Avatar Generation](#avatar-generation)
- [Configuration](#configuration)
- [API Endpoints](#api-endpoints)
- [Usage Examples](#usage-examples)
- [Best Practices](#best-practices)

## Overview

FastForgeV2 provides a complete image management solution with:

- **Secure file upload** with MIME type, size, and content validation
- **Automatic image optimization** with JPEG compression and resizing
- **Thumbnail generation** in multiple sizes for responsive UI
- **Fallback avatar generation** with initials and customizable styles
- **Integrity verification** using SHA256 checksums
- **Access control** with public/private file management

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Image Upload Flow                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. Upload Request                                          │
│     ↓                                                       │
│  2. FileService Validation                                  │
│     - MIME type detection (python-magic)                    │
│     - Magic number validation                               │
│     - Size & extension checks                               │
│     ↓                                                       │
│  3. Secure Storage                                          │
│     - UUID-based filename                                   │
│     - Year/month directory structure                        │
│     - SHA256 checksum calculation                           │
│     ↓                                                       │
│  4. Image Processing (if enabled)                           │
│     - Optimization: JPEG compression, resize to max 4096px  │
│     - Thumbnails: 150x150, 300x300, 600x600                 │
│     - EXIF orientation correction                           │
│     ↓                                                       │
│  5. Database Record Creation                                │
│     - File metadata                                         │
│     - Thumbnail paths                                       │
│     - Optimized image path                                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## File Upload System

### Features

- **MIME Type Detection**: Uses `python-magic` for accurate content-based detection
- **Magic Number Validation**: Verifies file signatures to prevent spoofing
- **Size Limits**: Configurable maximum file size (default: 10MB)
- **Extension Whitelist**: Only allowed file extensions are accepted
- **Checksum Verification**: SHA256 hashes ensure file integrity
- **UUID Filenames**: Non-enumerable filenames prevent security issues

### Supported Formats

**Images:**
- JPEG (`.jpg`, `.jpeg`)
- PNG (`.png`)
- GIF (`.gif`)
- WebP (`.webp`)
- BMP (`.bmp`)

**Documents:**
- PDF (`.pdf`)
- Text (`.txt`)
- CSV (`.csv`)

### File Model

```python
class File(BaseFastForgeDocument):
    filename: str                    # Original filename
    stored_filename: str             # UUID-based storage name
    filepath: str                    # Full path on disk
    mime_type: str                   # Detected MIME type
    file_extension: str              # File extension
    file_size: int                   # Size in bytes
    checksum: str                    # SHA256 checksum
    download_count: int              # Download counter
    last_downloaded_at: datetime     # Last download timestamp
    metadata: dict                   # Image dimensions, etc.
    thumbnails: dict[str, str]       # Thumbnail paths by size
    optimized_path: str | None       # Optimized version path
    is_public: bool                  # Public access flag
```

### Storage Structure

```
uploads/
├── 2024/
│   ├── 01/
│   │   ├── 550e8400-e29b-41d4-a716-446655440000.jpg
│   │   ├── 550e8400-e29b-41d4-a716-446655440000_optimized.jpg
│   │   └── thumbs/
│   │       ├── 550e8400-e29b-41d4-a716-446655440000_150x150.jpg
│   │       ├── 550e8400-e29b-41d4-a716-446655440000_300x300.jpg
│   │       └── 550e8400-e29b-41d4-a716-446655440000_600x600.jpg
│   └── 02/
└── avatars/
    ├── avatar_a1b2c3d4_circle_200.png
    └── avatar_e5f6g7h8_square_150.png
```

## Image Processing

### ImageProcessor Service

The `ImageProcessor` service handles all image manipulation operations.

#### Features

1. **Optimization**
   - JPEG compression with configurable quality (default: 85%)
   - Automatic resizing to max dimensions (default: 4096px)
   - EXIF orientation correction (prevents upside-down images)
   - PNG to JPEG conversion with white background

2. **Thumbnail Generation**
   - Multiple sizes: 150x150, 300x300, 600x600 (configurable)
   - Aspect ratio preservation
   - High-quality Lanczos resampling
   - Stored in `thumbs/` subdirectory

3. **Advanced Operations**
   - Custom resize with aspect ratio preservation
   - Center crop to square (for avatars)
   - Image information extraction

### Methods

#### `optimize_image(image_path, output_path=None) -> Path`

Optimizes an image with compression and resizing.

```python
from app.services.image_processor import ImageProcessor

processor = ImageProcessor()
optimized = processor.optimize_image(Path("uploads/original.jpg"))
# Returns: Path("uploads/original_optimized.jpg")
```

**Process:**
1. Corrects EXIF orientation
2. Converts RGBA → RGB with white background
3. Resizes if either dimension > MAX_IMAGE_DIMENSION (4096px)
4. Saves as JPEG with quality=85, progressive encoding

#### `generate_thumbnails(image_path, output_dir=None) -> dict[str, Path]`

Generates thumbnails in configured sizes.

```python
thumbnails = processor.generate_thumbnails(Path("uploads/image.jpg"))
# Returns: {
#     "150x150": Path("uploads/thumbs/image_150x150.jpg"),
#     "300x300": Path("uploads/thumbs/image_300x300.jpg"),
#     "600x600": Path("uploads/thumbs/image_600x600.jpg")
# }
```

#### `resize_image(image_path, width, height, output_path=None) -> Path`

Custom resize with aspect ratio preservation.

```python
resized = processor.resize_image(Path("image.jpg"), 800, 600)
# Fits within 800x600 box, maintains aspect ratio
```

#### `crop_to_square(image_path, size, output_path=None) -> Path`

Center crop to square (perfect for avatars).

```python
square = processor.crop_to_square(Path("image.jpg"), 200)
# Returns: 200x200 center-cropped image
```

## Avatar Generation

### AvatarGenerator Service

Generates fallback avatars with user initials when no profile picture is uploaded.

#### Features

- **Initials Extraction**: Automatically extracts up to 2 initials from name
- **Deterministic Colors**: MD5 hash generates consistent colors for same names
- **17-Color Palette**: Visually pleasing Material Design colors
- **4 Styles**: Circle, Square, Rounded Rectangle, Hexagon
- **Font Handling**: Cross-platform font fallbacks
- **Caching**: Generated avatars are cached on disk

### Color Palette

```python
COLOR_PALETTE = [
    "#E57373",  # Red
    "#F06292",  # Pink
    "#BA68C8",  # Purple
    "#9575CD",  # Deep Purple
    "#7986CB",  # Indigo
    "#64B5F6",  # Blue
    "#4FC3F7",  # Light Blue
    "#4DD0E1",  # Cyan
    "#4DB6AC",  # Teal
    "#81C784",  # Green
    "#AED581",  # Light Green
    "#DCE775",  # Lime
    "#FFD54F",  # Amber
    "#FFB74D",  # Orange
    "#FF8A65",  # Deep Orange
    "#A1887F",  # Brown
    "#90A4AE",  # Blue Grey
]
```

### Methods

#### `generate_avatar(name, size=200, style="circle", bg_color=None, text_color="#FFFFFF") -> Path`

Generates an avatar and saves to disk.

```python
from app.services.avatar_generator import AvatarGenerator

generator = AvatarGenerator()
avatar_path = generator.generate_avatar(
    name="John Doe",
    size=200,
    style="circle",
    bg_color=None,  # Auto-generated from name
    text_color="#FFFFFF"
)
# Returns: Path("uploads/avatars/avatar_a1b2c3d4_circle_200.png")
```

#### `generate_avatar_bytes(name, size=200, style="circle") -> bytes`

Generates avatar and returns PNG bytes (for API responses).

```python
avatar_bytes = generator.generate_avatar_bytes("Alice Smith", size=150)
# Returns: PNG image as bytes
```

### Initials Extraction

```python
"John Doe"           → "JD"
"Alice"              → "A"
"Jean-Pierre Martin" → "JM"
""                   → "?"
```

### Color Generation

Same name always generates the same color:

```python
hash_value = int(hashlib.md5(name.encode(), usedforsecurity=False).hexdigest(), 16)
color_index = hash_value % len(COLOR_PALETTE)
# "John Doe" → always same color
```

## Configuration

### Settings (`.env`)

```bash
# === FILE UPLOAD SETTINGS ===
UPLOAD_DIR=uploads
MAX_FILE_SIZE=10485760  # 10MB in bytes
ALLOWED_EXTENSIONS=jpg,jpeg,png,gif,webp,bmp,pdf,txt,csv

# === IMAGE PROCESSING SETTINGS ===
ENABLE_IMAGE_OPTIMIZATION=true
GENERATE_THUMBNAILS=true
THUMBNAIL_SIZES=150x150,300x300,600x600
IMAGE_QUALITY=85  # JPEG quality (1-100)
MAX_IMAGE_DIMENSION=4096  # Max width/height in pixels
```

### Access in Code

```python
from app.config.settings import get_settings

settings = get_settings()

# File settings
max_size = settings.MAX_FILE_SIZE
upload_dir = settings.UPLOAD_DIR

# Image settings
quality = settings.IMAGE_QUALITY
thumbnail_sizes = settings.thumbnail_sizes_list  # [(150, 150), (300, 300), ...]
```

## API Endpoints

### File Upload

#### `POST /files/upload`

Upload a file with validation and processing.

**Request:**
```bash
curl -X POST http://localhost:8000/files/upload \
  -H "Authorization: Bearer <token>" \
  -F "file=@image.jpg" \
  -F "is_public=false"
```

**Response:**
```json
{
  "public_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "image.jpg",
  "mime_type": "image/jpeg",
  "file_size": 1024000,
  "checksum": "abc123def456...",
  "is_public": false,
  "created_at": "2024-01-15T10:30:00Z",
  "thumbnails": {
    "150x150": "uploads/2024/01/thumbs/550e8400_150x150.jpg",
    "300x300": "uploads/2024/01/thumbs/550e8400_300x300.jpg",
    "600x600": "uploads/2024/01/thumbs/550e8400_600x600.jpg"
  },
  "optimized_path": "uploads/2024/01/550e8400_optimized.jpg"
}
```

### File Download

#### `GET /files/download/{file_id}`

Download a file with access control.

**Request:**
```bash
curl -X GET http://localhost:8000/files/download/550e8400-e29b-41d4-a716-446655440000 \
  -H "Authorization: Bearer <token>" \
  -o downloaded_file.jpg
```

### File Details

#### `GET /files/{file_id}`

Get file metadata.

**Response:**
```json
{
  "public_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "image.jpg",
  "stored_filename": "550e8400-e29b-41d4-a716-446655440000.jpg",
  "mime_type": "image/jpeg",
  "file_extension": "jpg",
  "file_size": 1024000,
  "file_size_formatted": "1.00 MB",
  "checksum": "abc123...",
  "download_count": 5,
  "last_downloaded_at": "2024-01-15T12:00:00Z",
  "metadata": {
    "width": 1920,
    "height": 1080,
    "format": "JPEG",
    "mode": "RGB",
    "optimized": true,
    "optimized_size": 512000,
    "thumbnail_count": 3
  },
  "thumbnails": {...},
  "optimized_path": "...",
  "is_public": false,
  "is_active": true,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z",
  "owner_id": "507f1f77bcf86cd799439011"
}
```

### List Files

#### `GET /files/?page=1&limit=20`

Get paginated list of user's files.

**Response:**
```json
{
  "total": 42,
  "page": 1,
  "limit": 20,
  "files": [...]
}
```

### Update File Metadata

#### `PATCH /files/{file_id}`

Update file metadata.

**Request:**
```json
{
  "filename": "new_name.jpg",
  "is_public": true,
  "metadata": {
    "description": "Profile picture"
  }
}
```

### Delete File

#### `DELETE /files/{file_id}?hard_delete=false`

Delete a file (soft delete by default).

- `hard_delete=false` (default): Sets `is_active=false`, preserves file
- `hard_delete=true`: Permanently deletes file, thumbnails, and optimized version

### Avatar Generation

#### `GET /avatars/generate`

Generate avatar with full control.

**Request:**
```bash
curl "http://localhost:8000/avatars/generate?name=John%20Doe&size=200&style=circle&text_color=%23FFFFFF"
```

**Query Parameters:**
- `name` (required): Full name for initials
- `size` (optional, default=200): Avatar size in pixels (32-512)
- `style` (optional, default="circle"): `circle`, `square`, `rounded`, `hexagon`
- `bg_color` (optional): Background color in hex (e.g., `#FF5733`). Auto-generated if not provided
- `text_color` (optional, default="#FFFFFF"): Text color in hex

**Response:** PNG image with `Cache-Control: public, max-age=31536000` (1 year)

#### `GET /avatars/generate/{username}`

Simplified avatar generation for username.

**Request:**
```bash
curl "http://localhost:8000/avatars/generate/johndoe?size=150&style=rounded"
```

## Usage Examples

### Python Client - Upload File

```python
import requests

url = "http://localhost:8000/files/upload"
headers = {"Authorization": f"Bearer {token}"}

with open("image.jpg", "rb") as f:
    files = {"file": f}
    data = {"is_public": "false"}
    response = requests.post(url, headers=headers, files=files, data=data)

result = response.json()
print(f"File uploaded: {result['public_id']}")
print(f"Thumbnails: {result['thumbnails']}")
```

### JavaScript - Upload with Preview

```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);
formData.append('is_public', false);

const response = await fetch('/files/upload', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`
  },
  body: formData
});

const result = await response.json();
console.log('Uploaded:', result.public_id);

// Use thumbnail for preview
const thumbUrl = result.thumbnails['300x300'];
document.getElementById('preview').src = thumbUrl;
```

### HTML Form

```html
<form action="/files/upload" method="POST" enctype="multipart/form-data">
  <input type="file" name="file" accept="image/*" required>
  <label>
    <input type="checkbox" name="is_public" value="true">
    Make public
  </label>
  <button type="submit">Upload</button>
</form>
```

### Python Client - Avatar Generation

```python
import requests

url = "http://localhost:8000/avatars/generate"
params = {
    "name": "Alice Smith",
    "size": 200,
    "style": "circle"
}

response = requests.get(url, params=params)

# Save avatar
with open("avatar.png", "wb") as f:
    f.write(response.content)
```

### Use Avatar in HTML

```html
<img
  src="/avatars/generate?name=John%20Doe&size=150&style=circle"
  alt="John Doe"
  class="avatar"
/>

<!-- Or simplified route -->
<img
  src="/avatars/generate/johndoe?size=100"
  alt="johndoe"
/>
```

## Best Practices

### Security

1. **Always validate file types**: Never trust client-provided MIME types
2. **Use magic number validation**: Prevents MIME type spoofing
3. **Limit file sizes**: Prevent DoS attacks via large uploads
4. **Non-enumerable filenames**: UUID-based names prevent directory traversal
5. **Access control**: Check ownership before allowing downloads/modifications
6. **Checksum verification**: Detect file corruption or tampering

### Performance

1. **Enable optimization**: Reduces storage and bandwidth usage
2. **Generate thumbnails**: Serve appropriate sizes for different contexts
3. **Use caching headers**: Avatars have 1-year cache for optimal performance
4. **Async processing**: Consider background jobs for large files
5. **CDN integration**: Serve static files from CDN in production

### Storage

1. **Year/month structure**: Prevents filesystem limitations on file count per directory
2. **Regular cleanup**: Remove soft-deleted files after retention period
3. **Backup strategy**: Include both database records and upload directory
4. **Monitor disk usage**: Set up alerts for low disk space

### User Experience

1. **Show upload progress**: Use JavaScript FileReader API
2. **Client-side validation**: Check size/type before upload
3. **Thumbnail previews**: Display 300x300 thumbs in lists
4. **Lazy loading**: Load images on demand
5. **Fallback avatars**: Always show initials avatar if no profile picture

### Code Organization

```python
# Service layer - business logic
from app.services.file import FileService
from app.services.image_processor import ImageProcessor
from app.services.avatar_generator import AvatarGenerator

# Models - data structure
from app.models.file import File

# Schemas - API validation
from app.schemas.file import FileUploadResponse, FileDetailResponse

# Routes - API endpoints
from app.api.routes.files import router as files_router
from app.api.routes.avatars import router as avatars_router

# Exceptions - error handling
from app.core.exceptions.files import (
    FileSizeExceededException,
    InvalidFileTypeException,
    FileNotFoundException
)
```

## Error Handling

### Common Exceptions

| Exception | Status Code | Description |
|-----------|-------------|-------------|
| `FileSizeExceededException` | 413 | File size exceeds MAX_FILE_SIZE |
| `InvalidFileTypeException` | 415 | MIME type not in ALLOWED_MIME_TYPES |
| `InvalidFileExtensionException` | 415 | Extension not in ALLOWED_EXTENSIONS |
| `MaliciousFileDetectedException` | 422 | Magic number validation failed |
| `FileNotFoundException` | 404 | File doesn't exist or inactive |
| `FileAccessDeniedException` | 403 | User lacks permission |
| `FileCorruptedException` | 422 | Checksum verification failed |
| `FileUploadFailedException` | 500 | Upload process failed |
| `FileDeletionFailedException` | 500 | Deletion process failed |

### Example Error Response

```json
{
  "detail": {
    "message": "File size (15728640 bytes) exceeds maximum allowed size (10485760 bytes)",
    "status_code": 413
  }
}
```

## Testing

### Unit Tests

```python
import pytest
from pathlib import Path
from app.services.image_processor import ImageProcessor

def test_optimize_image():
    processor = ImageProcessor()
    original = Path("tests/fixtures/large_image.jpg")
    optimized = processor.optimize_image(original)

    assert optimized.exists()
    assert optimized.stat().st_size < original.stat().st_size

def test_generate_thumbnails():
    processor = ImageProcessor()
    image = Path("tests/fixtures/test_image.jpg")
    thumbnails = processor.generate_thumbnails(image)

    assert "150x150" in thumbnails
    assert "300x300" in thumbnails
    assert all(thumb.exists() for thumb in thumbnails.values())

def test_avatar_generation():
    from app.services.avatar_generator import AvatarGenerator

    generator = AvatarGenerator()
    avatar = generator.generate_avatar("John Doe", size=200, style="circle")

    assert avatar.exists()
    assert avatar.suffix == ".png"
```

### Integration Tests

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_file_upload(client: AsyncClient, auth_headers: dict):
    files = {"file": ("test.jpg", open("tests/fixtures/test.jpg", "rb"), "image/jpeg")}

    response = await client.post("/files/upload", headers=auth_headers, files=files)

    assert response.status_code == 201
    data = response.json()
    assert "public_id" in data
    assert "thumbnails" in data
    assert len(data["thumbnails"]) == 3

@pytest.mark.asyncio
async def test_avatar_generation(client: AsyncClient):
    response = await client.get("/avatars/generate?name=Test%20User&size=150")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert "cache-control" in response.headers
```

## Monitoring

### Metrics to Track

1. **Upload success rate**: Percentage of successful uploads
2. **Average file size**: Monitor storage growth
3. **Processing time**: Optimization and thumbnail generation duration
4. **Storage usage**: Total disk space used
5. **Download count**: Popular files
6. **Error rate**: Failed uploads by type

### Logging

```python
import logging

logger = logging.getLogger(__name__)

logger.info(f"File uploaded: {file_id}, size: {file_size}, user: {user_id}")
logger.warning(f"Large file uploaded: {file_size} bytes exceeds recommended size")
logger.error(f"File upload failed: {error_message}")
```

## Migration Guide

### Upgrading from Previous Versions

If you have existing files without thumbnails/optimization:

```python
from app.services.file import FileService
from app.services.image_processor import ImageProcessor
from app.models.file import File

async def migrate_existing_files():
    """Generate thumbnails and optimized versions for existing files."""
    processor = ImageProcessor()

    async for file_doc in File.find(File.is_active):
        if file_doc.is_image() and not file_doc.thumbnails:
            filepath = Path(file_doc.filepath)

            # Generate optimized version
            optimized = processor.optimize_image(filepath)
            file_doc.optimized_path = str(optimized)

            # Generate thumbnails
            thumbnails = processor.generate_thumbnails(filepath)
            file_doc.thumbnails = {size: str(path) for size, path in thumbnails.items()}

            await file_doc.save()
            print(f"Migrated: {file_doc.filename}")
```

## See Also

- [Model Configuration Usage](MODEL_CONFIG_USAGE.md) - File model configuration
- [Admin Setup](ADMIN_SETUP.md) - Admin interface for file management
- [Permission Examples](PERMISSION_EXAMPLES.md) - File access control
