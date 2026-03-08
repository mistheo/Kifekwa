"""
Image processing service for resize, thumbnails, and optimization.

This module provides comprehensive image processing capabilities:
- Image resizing with aspect ratio preservation
- Thumbnail generation in multiple sizes
- Image optimization and compression
- Format conversion
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

from app.config.settings import get_settings


class ImageProcessor:
    """
    Service for image processing operations.

    This service handles:
    - Automatic image resizing to max dimensions
    - Thumbnail generation in configurable sizes
    - Image optimization and compression
    - EXIF orientation correction
    - Format conversion (e.g., PNG to JPEG for smaller size)

    Examples
    --------
    >>> processor = ImageProcessor()
    >>> optimized_path = processor.optimize_image(original_path)
    >>> thumbnails = processor.generate_thumbnails(original_path)
    """

    def __init__(self) -> None:
        """Initialize image processor with settings."""
        self.settings = get_settings()
        self.max_dimension = self.settings.MAX_IMAGE_DIMENSION
        self.thumbnail_sizes = self.settings.thumbnail_sizes_list
        self.image_quality = self.settings.IMAGE_QUALITY

    def optimize_image(self, image_path: Path, output_path: Path | None = None) -> Path:
        """
        Optimize an image by compressing and resizing if needed.

        Parameters
        ----------
        image_path : Path
            Path to the original image.
        output_path : Path | None
            Path for optimized image (default: same as input with _optimized suffix).

        Returns
        -------
        Path
            Path to the optimized image.

        Notes
        -----
        - Resizes if either dimension exceeds MAX_IMAGE_DIMENSION
        - Applies JPEG compression with configurable quality
        - Corrects EXIF orientation
        - Converts PNG to JPEG if no transparency
        """
        # Open image
        with Image.open(image_path) as img:
            # Correct EXIF orientation
            img = ImageOps.exif_transpose(img)

            # Convert RGBA to RGB if saving as JPEG
            if img.mode in ("RGBA", "LA", "P"):
                # Check if image has transparency
                if img.mode == "RGBA":
                    # Convert to RGB with white background
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])  # Use alpha channel as mask
                    img = background
                else:
                    img = img.convert("RGB")

            # Resize if needed
            if img.width > self.max_dimension or img.height > self.max_dimension:
                img = self._resize_keep_aspect(img, self.max_dimension)

            # Determine output path
            if output_path is None:
                output_path = image_path.parent / f"{image_path.stem}_optimized.jpg"

            # Save optimized
            img.save(
                output_path,
                format="JPEG",
                quality=self.image_quality,
                optimize=True,
                progressive=True,
            )

        return output_path

    def generate_thumbnails(
        self, image_path: Path, output_dir: Path | None = None
    ) -> dict[str, Path]:
        """
        Generate thumbnails in multiple sizes.

        Parameters
        ----------
        image_path : Path
            Path to the original image.
        output_dir : Path | None
            Directory for thumbnails (default: thumbs/ subdirectory).

        Returns
        -------
        dict[str, Path]
            Dictionary mapping size string to thumbnail path.
            Example: {"150x150": Path("thumbs/image_150x150.jpg")}
        """
        thumbnails: dict[str, Path] = {}

        # Determine output directory
        if output_dir is None:
            output_dir = image_path.parent / "thumbs"
        output_dir.mkdir(parents=True, exist_ok=True)

        # Open original image
        with Image.open(image_path) as img:
            # Correct EXIF orientation
            img = ImageOps.exif_transpose(img)

            # Convert RGBA to RGB if needed
            if img.mode in ("RGBA", "LA", "P"):
                if img.mode == "RGBA":
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    img = background
                else:
                    img = img.convert("RGB")

            # Generate each thumbnail size
            for width, height in self.thumbnail_sizes:
                size_str = f"{width}x{height}"
                thumb_path = output_dir / f"{image_path.stem}_{size_str}.jpg"

                # Create thumbnail (preserves aspect ratio, fits within box)
                thumb = img.copy()
                thumb.thumbnail((width, height), Image.Resampling.LANCZOS)

                # Save thumbnail
                thumb.save(
                    thumb_path,
                    format="JPEG",
                    quality=self.image_quality,
                    optimize=True,
                )

                thumbnails[size_str] = thumb_path

        return thumbnails

    def resize_image(
        self, image_path: Path, width: int, height: int, output_path: Path | None = None
    ) -> Path:
        """
        Resize an image to specific dimensions.

        Parameters
        ----------
        image_path : Path
            Path to the original image.
        width : int
            Target width in pixels.
        height : int
            Target height in pixels.
        output_path : Path | None
            Path for resized image (default: same as input with _WxH suffix).

        Returns
        -------
        Path
            Path to the resized image.

        Notes
        -----
        - Maintains aspect ratio (fits within width x height box)
        - Uses high-quality Lanczos resampling
        """
        with Image.open(image_path) as img:
            # Correct EXIF orientation
            img = ImageOps.exif_transpose(img)

            # Convert RGBA to RGB if needed
            if img.mode in ("RGBA", "LA", "P"):
                if img.mode == "RGBA":
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    img = background
                else:
                    img = img.convert("RGB")

            # Resize maintaining aspect ratio
            img.thumbnail((width, height), Image.Resampling.LANCZOS)

            # Determine output path
            if output_path is None:
                output_path = image_path.parent / f"{image_path.stem}_{width}x{height}.jpg"

            # Save resized image
            img.save(
                output_path,
                format="JPEG",
                quality=self.image_quality,
                optimize=True,
            )

        return output_path

    def crop_to_square(self, image_path: Path, size: int, output_path: Path | None = None) -> Path:
        """
        Crop an image to a square with center cropping.

        Parameters
        ----------
        image_path : Path
            Path to the original image.
        size : int
            Size of the square (width and height).
        output_path : Path | None
            Path for cropped image (default: same as input with _square suffix).

        Returns
        -------
        Path
            Path to the cropped square image.

        Notes
        -----
        - Centers the crop on the image
        - Useful for avatars and profile pictures
        """
        with Image.open(image_path) as img:
            # Correct EXIF orientation
            img = ImageOps.exif_transpose(img)

            # Convert RGBA to RGB if needed
            if img.mode in ("RGBA", "LA", "P"):
                if img.mode == "RGBA":
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    img = background
                else:
                    img = img.convert("RGB")

            # Calculate crop coordinates (center crop)
            width, height = img.size
            min_dimension = min(width, height)

            left = (width - min_dimension) // 2
            top = (height - min_dimension) // 2
            right = left + min_dimension
            bottom = top + min_dimension

            # Crop to square
            img = img.crop((left, top, right, bottom))

            # Resize to target size
            img = img.resize((size, size), Image.Resampling.LANCZOS)

            # Determine output path
            if output_path is None:
                output_path = image_path.parent / f"{image_path.stem}_square_{size}.jpg"

            # Save cropped image
            img.save(
                output_path,
                format="JPEG",
                quality=self.image_quality,
                optimize=True,
            )

        return output_path

    def get_image_info(self, image_path: Path) -> dict[str, int | str]:
        """
        Extract image information.

        Parameters
        ----------
        image_path : Path
            Path to the image.

        Returns
        -------
        dict[str, int | str]
            Image information (width, height, format, mode).
        """
        with Image.open(image_path) as img:
            return {
                "width": img.width,
                "height": img.height,
                "format": img.format or "unknown",
                "mode": img.mode,
            }

    # ==========================================================================
    # PRIVATE METHODS
    # ==========================================================================

    def _resize_keep_aspect(self, img: Image.Image, max_dimension: int) -> Image.Image:
        """
        Resize image maintaining aspect ratio.

        Parameters
        ----------
        img : Image.Image
            PIL Image object.
        max_dimension : int
            Maximum width or height.

        Returns
        -------
        Image.Image
            Resized image.
        """
        width, height = img.size

        # Calculate new dimensions
        if width > height:
            new_width = max_dimension
            new_height = int((height / width) * max_dimension)
        else:
            new_height = max_dimension
            new_width = int((width / height) * max_dimension)

        # Resize
        return img.resize((new_width, new_height), Image.Resampling.LANCZOS)
