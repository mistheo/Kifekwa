"""
Avatar generator service for fallback avatars with initials.

This module provides avatar generation with:
- Initials extraction from name
- Color generation based on string hash or user preference
- Multiple styles (circle, square, rounded, hexagon)
- Configurable size and colors
"""

from __future__ import annotations

import hashlib
import math
import random
from io import BytesIO
from pathlib import Path
from typing import ClassVar, Literal

from PIL import Image, ImageDraw, ImageFont

from app.config.settings import get_settings

AvatarStyle = Literal["circle", "square", "rounded", "hexagon"]


class AvatarGenerator:
    """
    Service for generating fallback avatars with initials.

    This service handles:
    - Initials extraction from full name
    - Color generation from string (deterministic)
    - Avatar generation in multiple styles
    - Customizable fonts, sizes, and colors

    Examples
    --------
    >>> generator = AvatarGenerator()
    >>> avatar_path = generator.generate_avatar("John Doe", size=200)
    >>> # Creates a circular avatar with "JD" initials
    """

    # Predefined color palette (visually pleasing colors)
    COLOR_PALETTE: ClassVar[list[str]] = [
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

    def __init__(self) -> None:
        """Initialize avatar generator with settings."""
        self.settings = get_settings()

    def generate_avatar(
        self,
        name: str,
        size: int = 200,
        style: AvatarStyle = "circle",
        bg_color: str | None = None,
        text_color: str = "#FFFFFF",
        output_path: Path | None = None,
    ) -> Path:
        """
        Generate an avatar image with initials.

        Parameters
        ----------
        name : str
            Full name to extract initials from.
        size : int
            Avatar size in pixels (width and height).
        style : AvatarStyle
            Avatar style (circle, square, rounded, hexagon).
        bg_color : str | None
            Background color (hex like '#FF5733', 'random', or None for auto-generated).
        text_color : str
            Text color for initials (hex like '#FFFFFF' or 'random').
        output_path : Path | None
            Path to save avatar. If None, saves to temp directory.

        Returns
        -------
        Path
            Path to generated avatar image.

        Examples
        --------
        >>> generator = AvatarGenerator()
        >>> avatar = generator.generate_avatar("Alice Smith", size=150, style="circle")
        >>> # Creates a circular avatar with "AS" initials
        """
        # Extract initials
        initials = self._extract_initials(name)

        # Process colors
        bg_color = self._process_color(bg_color, name)
        text_color = self._process_color(text_color, name) if text_color else "#FFFFFF"

        # Create image
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Draw background shape
        if style == "circle":
            self._draw_circle(draw, size, bg_color)
        elif style == "square":
            self._draw_square(draw, size, bg_color)
        elif style == "rounded":
            self._draw_rounded_square(draw, size, bg_color)
        elif style == "hexagon":
            self._draw_hexagon(draw, size, bg_color)

        # Draw initials
        self._draw_text(draw, initials, size, text_color)

        # Determine output path
        if output_path is None:
            upload_dir = Path(self.settings.UPLOAD_DIR) / "avatars"
            upload_dir.mkdir(parents=True, exist_ok=True)
            name_hash = hashlib.md5(name.encode(), usedforsecurity=False).hexdigest()[:8]
            output_path = upload_dir / f"avatar_{name_hash}_{style}_{size}.png"

        # Save image
        img.save(output_path, format="PNG")

        return output_path

    def generate_avatar_bytes(
        self,
        name: str,
        size: int = 200,
        style: AvatarStyle = "circle",
        bg_color: str | None = None,
        text_color: str = "#FFFFFF",
    ) -> bytes:
        """
        Generate avatar and return as bytes (for API responses).

        Parameters
        ----------
        name : str
            Full name to extract initials from.
        size : int
            Avatar size in pixels.
        style : AvatarStyle
            Avatar style.
        bg_color : str | None
            Background color (hex like '#FF5733', 'random', or None for auto-generated).
        text_color : str
            Text color for initials (hex like '#FFFFFF' or 'random').

        Returns
        -------
        bytes
            PNG image data as bytes.
        """
        # Extract initials
        initials = self._extract_initials(name)

        # Process colors
        bg_color = self._process_color(bg_color, name)
        text_color = self._process_color(text_color, name) if text_color else "#FFFFFF"

        # Create image
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Draw background shape
        if style == "circle":
            self._draw_circle(draw, size, bg_color)
        elif style == "square":
            self._draw_square(draw, size, bg_color)
        elif style == "rounded":
            self._draw_rounded_square(draw, size, bg_color)
        elif style == "hexagon":
            self._draw_hexagon(draw, size, bg_color)

        # Draw initials
        self._draw_text(draw, initials, size, text_color)

        # Convert to bytes
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        return buffer.getvalue()

    # ==========================================================================
    # PRIVATE METHODS
    # ==========================================================================

    def _extract_initials(self, name: str, max_initials: int = 2) -> str:
        """
        Extract initials from a name.

        Parameters
        ----------
        name : str
            Full name.
        max_initials : int
            Maximum number of initials to extract.

        Returns
        -------
        str
            Extracted initials (uppercase).

        Examples
        --------
        >>> generator._extract_initials("John Doe")
        'JD'
        >>> generator._extract_initials("Alice")
        'A'
        >>> generator._extract_initials("Jean-Pierre Martin")
        'JM'
        """
        # Clean and split name
        words = name.strip().split()

        if not words:
            return "?"

        # Extract first letter of each word
        initials = "".join(word[0].upper() for word in words if word)

        # Limit to max_initials
        return initials[:max_initials] if initials else "?"

    def _generate_color_from_string(self, text: str) -> str:
        """
        Generate a deterministic color from a string.

        Parameters
        ----------
        text : str
            Input string (e.g., name, email).

        Returns
        -------
        str
            Hex color code.

        Notes
        -----
        Uses MD5 hash to deterministically select from color palette.
        Same input always produces same color.
        """
        # Generate hash
        hash_value = int(hashlib.md5(text.encode(), usedforsecurity=False).hexdigest(), 16)

        # Select color from palette
        color_index = hash_value % len(self.COLOR_PALETTE)
        return self.COLOR_PALETTE[color_index]

    def _generate_random_color(self) -> str:
        """
        Generate a random color from the color palette.

        Returns
        -------
        str
            Random hex color code from the palette.
        """
        return random.choice(self.COLOR_PALETTE)

    def _process_color(self, color: str | None, fallback_text: str) -> str:
        """
        Process color value: handle hex, 'random', or None.

        Parameters
        ----------
        color : str | None
            Color value (hex like '#FF5733', 'random', or None).
        fallback_text : str
            Text to use for deterministic color generation if color is None.

        Returns
        -------
        str
            Valid hex color code.
        """
        if color is None:
            return self._generate_color_from_string(fallback_text)
        if color.lower() == "random":
            return self._generate_random_color()
        # Assume it's a valid hex color
        return color

    def _hex_to_rgb(self, hex_color: str) -> tuple[int, int, int]:
        """
        Convert hex color to RGB tuple.

        Parameters
        ----------
        hex_color : str
            Hex color code (e.g., "#FF5733").

        Returns
        -------
        tuple[int, int, int]
            RGB values (0-255).
        """
        hex_color = hex_color.lstrip("#")
        return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]

    def _draw_circle(self, draw: ImageDraw.ImageDraw, size: int, color: str) -> None:
        """Draw a filled circle."""
        rgb = self._hex_to_rgb(color)
        draw.ellipse([0, 0, size, size], fill=rgb)

    def _draw_square(self, draw: ImageDraw.ImageDraw, size: int, color: str) -> None:
        """Draw a filled square."""
        rgb = self._hex_to_rgb(color)
        draw.rectangle([0, 0, size, size], fill=rgb)

    def _draw_rounded_square(
        self, draw: ImageDraw.ImageDraw, size: int, color: str, radius: int | None = None
    ) -> None:
        """Draw a rounded square."""
        if radius is None:
            radius = size // 10  # 10% of size

        rgb = self._hex_to_rgb(color)
        draw.rounded_rectangle([0, 0, size, size], radius=radius, fill=rgb)

    def _draw_hexagon(self, draw: ImageDraw.ImageDraw, size: int, color: str) -> None:
        """Draw a filled hexagon."""
        rgb = self._hex_to_rgb(color)

        # Calculate hexagon points
        center = size / 2
        radius = size / 2

        points = []
        for i in range(6):
            angle = 60 * i
            x = center + radius * math.cos(math.radians(angle))
            y = center + radius * math.sin(math.radians(angle))
            points.append((x, y))

        draw.polygon(points, fill=rgb)

    def _draw_text(self, draw: ImageDraw.ImageDraw, text: str, size: int, color: str) -> None:
        """
        Draw centered text on the image.

        Parameters
        ----------
        draw : ImageDraw.ImageDraw
            PIL ImageDraw object.
        text : str
            Text to draw (initials).
        size : int
            Image size.
        color : str
            Text color (hex).
        """
        rgb = self._hex_to_rgb(color)

        # Calculate font size (approximately 40% of image size)
        font_size = int(size * 0.4)

        # Try to load a nice font, fallback to default if not available
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont
        try:
            # Try common font locations
            font_paths = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "C:\\Windows\\Fonts\\arial.ttf",
            ]

            font_loaded = False
            for font_path in font_paths:
                try:
                    font = ImageFont.truetype(font_path, font_size)
                    font_loaded = True
                    break
                except OSError:
                    continue

            if not font_loaded:
                font = ImageFont.load_default()

        except Exception:
            font = ImageFont.load_default()

        # Get text bounding box
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # Calculate centered position
        x = (size - text_width) / 2 - bbox[0]
        y = (size - text_height) / 2 - bbox[1]

        # Draw text
        draw.text((x, y), text, fill=rgb, font=font)
