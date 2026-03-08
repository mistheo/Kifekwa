"""
Unit tests for avatar generator service.

Tests cover:
- Initials extraction
- Color generation (deterministic, random, hex)
- Avatar generation with different styles
- Hex color and 'random' value support
"""

from __future__ import annotations

from io import BytesIO
from typing import TYPE_CHECKING

import pytest
from PIL import Image

from app.services.avatar_generator import AvatarGenerator

if TYPE_CHECKING:
    from pathlib import Path


class TestAvatarGenerator:
    """Test suite for AvatarGenerator service."""

    @pytest.fixture
    def generator(self) -> AvatarGenerator:
        """Create avatar generator instance."""
        return AvatarGenerator()

    # ==========================================================================
    # INITIALS EXTRACTION TESTS
    # ==========================================================================

    def test_extract_initials_full_name(self, generator: AvatarGenerator) -> None:
        """Test initials extraction from full name."""
        assert generator._extract_initials("John Doe") == "JD"
        assert generator._extract_initials("Alice Smith") == "AS"
        assert generator._extract_initials("Bob Johnson") == "BJ"

    def test_extract_initials_single_name(self, generator: AvatarGenerator) -> None:
        """Test initials extraction from single name."""
        assert generator._extract_initials("Alice") == "A"
        assert generator._extract_initials("Bob") == "B"

    def test_extract_initials_three_names(self, generator: AvatarGenerator) -> None:
        """Test initials extraction from three names (max 2)."""
        assert generator._extract_initials("John Paul Jones") == "JP"
        assert generator._extract_initials("Mary Jane Watson") == "MJ"

    def test_extract_initials_empty_string(self, generator: AvatarGenerator) -> None:
        """Test initials extraction from empty string."""
        assert generator._extract_initials("") == "?"
        assert generator._extract_initials("   ") == "?"

    def test_extract_initials_lowercase(self, generator: AvatarGenerator) -> None:
        """Test initials are uppercase."""
        assert generator._extract_initials("john doe") == "JD"
        assert generator._extract_initials("alice") == "A"

    # ==========================================================================
    # COLOR GENERATION TESTS
    # ==========================================================================

    def test_generate_color_from_string_deterministic(self, generator: AvatarGenerator) -> None:
        """Test color generation is deterministic (same input = same color)."""
        color1 = generator._generate_color_from_string("John Doe")
        color2 = generator._generate_color_from_string("John Doe")
        assert color1 == color2

    def test_generate_color_from_string_different_inputs(self, generator: AvatarGenerator) -> None:
        """Test different inputs produce different colors (usually)."""
        color1 = generator._generate_color_from_string("John Doe")
        color2 = generator._generate_color_from_string("Alice Smith")
        # Not guaranteed to be different, but very likely with 17 colors
        assert isinstance(color1, str)
        assert isinstance(color2, str)
        assert color1.startswith("#")
        assert color2.startswith("#")

    def test_generate_color_from_string_valid_hex(self, generator: AvatarGenerator) -> None:
        """Test generated color is valid hex format."""
        color = generator._generate_color_from_string("Test User")
        assert color.startswith("#")
        assert len(color) == 7
        assert color in generator.COLOR_PALETTE

    def test_generate_random_color(self, generator: AvatarGenerator) -> None:
        """Test random color generation returns valid color from palette."""
        color = generator._generate_random_color()
        assert color in generator.COLOR_PALETTE
        assert color.startswith("#")
        assert len(color) == 7

    def test_generate_random_color_multiple_calls(self, generator: AvatarGenerator) -> None:
        """Test random color can produce different colors."""
        colors = {generator._generate_random_color() for _ in range(50)}
        # With 17 colors and 50 tries, we should get more than 1 unique color
        assert len(colors) > 1

    # ==========================================================================
    # COLOR PROCESSING TESTS
    # ==========================================================================

    def test_process_color_none_uses_fallback(self, generator: AvatarGenerator) -> None:
        """Test None color uses deterministic generation from fallback text."""
        color = generator._process_color(None, "John Doe")
        expected = generator._generate_color_from_string("John Doe")
        assert color == expected

    def test_process_color_random_string(self, generator: AvatarGenerator) -> None:
        """Test 'random' string generates random color."""
        color = generator._process_color("random", "John Doe")
        assert color in generator.COLOR_PALETTE
        assert color.startswith("#")

    def test_process_color_random_case_insensitive(self, generator: AvatarGenerator) -> None:
        """Test 'random' is case insensitive."""
        for variant in ["random", "Random", "RANDOM", "RaNdOm"]:
            color = generator._process_color(variant, "John Doe")
            assert color in generator.COLOR_PALETTE

    def test_process_color_hex_passthrough(self, generator: AvatarGenerator) -> None:
        """Test hex color is passed through unchanged."""
        hex_color = "#FF5733"
        color = generator._process_color(hex_color, "John Doe")
        assert color == hex_color

    def test_process_color_various_hex_values(self, generator: AvatarGenerator) -> None:
        """Test various hex color values are preserved."""
        hex_colors = ["#FF5733", "#00FF00", "#123456", "#ABCDEF", "#ffffff"]
        for hex_color in hex_colors:
            color = generator._process_color(hex_color, "Test")
            assert color == hex_color

    # ==========================================================================
    # HEX TO RGB CONVERSION TESTS
    # ==========================================================================

    def test_hex_to_rgb_conversion(self, generator: AvatarGenerator) -> None:
        """Test hex to RGB conversion."""
        assert generator._hex_to_rgb("#FF5733") == (255, 87, 51)
        assert generator._hex_to_rgb("#FFFFFF") == (255, 255, 255)
        assert generator._hex_to_rgb("#000000") == (0, 0, 0)
        assert generator._hex_to_rgb("#00FF00") == (0, 255, 0)

    def test_hex_to_rgb_without_hash(self, generator: AvatarGenerator) -> None:
        """Test hex to RGB handles missing # prefix."""
        assert generator._hex_to_rgb("FF5733") == (255, 87, 51)
        assert generator._hex_to_rgb("#FF5733") == (255, 87, 51)

    # ==========================================================================
    # AVATAR GENERATION TESTS (BYTES)
    # ==========================================================================

    def test_generate_avatar_bytes_basic(self, generator: AvatarGenerator) -> None:
        """Test basic avatar generation returns valid PNG bytes."""
        avatar_bytes = generator.generate_avatar_bytes(name="John Doe", size=200, style="circle")
        assert isinstance(avatar_bytes, bytes)
        assert len(avatar_bytes) > 0

        # Verify it's a valid PNG
        img = Image.open(BytesIO(avatar_bytes))
        assert img.format == "PNG"
        assert img.size == (200, 200)

    def test_generate_avatar_bytes_with_hex_colors(self, generator: AvatarGenerator) -> None:
        """Test avatar generation with custom hex colors."""
        avatar_bytes = generator.generate_avatar_bytes(
            name="Alice Smith",
            size=150,
            style="circle",
            bg_color="#FF5733",
            text_color="#FFFFFF",
        )
        assert isinstance(avatar_bytes, bytes)
        assert len(avatar_bytes) > 0

        # Verify it's a valid PNG
        img = Image.open(BytesIO(avatar_bytes))
        assert img.format == "PNG"
        assert img.size == (150, 150)

    def test_generate_avatar_bytes_with_random_bg_color(self, generator: AvatarGenerator) -> None:
        """Test avatar generation with random background color."""
        avatar_bytes = generator.generate_avatar_bytes(
            name="Bob Johnson",
            size=200,
            style="circle",
            bg_color="random",
            text_color="#FFFFFF",
        )
        assert isinstance(avatar_bytes, bytes)
        assert len(avatar_bytes) > 0

        # Verify it's a valid PNG
        img = Image.open(BytesIO(avatar_bytes))
        assert img.format == "PNG"

    def test_generate_avatar_bytes_with_random_text_color(self, generator: AvatarGenerator) -> None:
        """Test avatar generation with random text color."""
        avatar_bytes = generator.generate_avatar_bytes(
            name="Charlie Brown",
            size=200,
            style="circle",
            bg_color="#FF5733",
            text_color="random",
        )
        assert isinstance(avatar_bytes, bytes)
        assert len(avatar_bytes) > 0

        # Verify it's a valid PNG
        img = Image.open(BytesIO(avatar_bytes))
        assert img.format == "PNG"

    def test_generate_avatar_bytes_with_both_random_colors(
        self, generator: AvatarGenerator
    ) -> None:
        """Test avatar generation with both colors random."""
        avatar_bytes = generator.generate_avatar_bytes(
            name="Diana Prince",
            size=200,
            style="circle",
            bg_color="random",
            text_color="random",
        )
        assert isinstance(avatar_bytes, bytes)
        assert len(avatar_bytes) > 0

        # Verify it's a valid PNG
        img = Image.open(BytesIO(avatar_bytes))
        assert img.format == "PNG"

    def test_generate_avatar_bytes_different_styles(self, generator: AvatarGenerator) -> None:
        """Test avatar generation with different styles."""
        styles = ["circle", "square", "rounded", "hexagon"]
        for style in styles:
            avatar_bytes = generator.generate_avatar_bytes(
                name="Test User",
                size=200,
                style=style,  # type: ignore[arg-type]
            )
            assert isinstance(avatar_bytes, bytes)
            assert len(avatar_bytes) > 0

            # Verify it's a valid PNG
            img = Image.open(BytesIO(avatar_bytes))
            assert img.format == "PNG"

    def test_generate_avatar_bytes_different_sizes(self, generator: AvatarGenerator) -> None:
        """Test avatar generation with different sizes."""
        sizes = [32, 64, 100, 200, 300, 512]
        for size in sizes:
            avatar_bytes = generator.generate_avatar_bytes(
                name="Test User", size=size, style="circle"
            )
            assert isinstance(avatar_bytes, bytes)

            # Verify correct size
            img = Image.open(BytesIO(avatar_bytes))
            assert img.size == (size, size)

    # ==========================================================================
    # AVATAR GENERATION TESTS (FILE)
    # ==========================================================================

    def test_generate_avatar_file_basic(self, generator: AvatarGenerator, tmp_path: Path) -> None:
        """Test avatar generation to file."""
        output_path = tmp_path / "avatar.png"
        result_path = generator.generate_avatar(
            name="John Doe", size=200, style="circle", output_path=output_path
        )

        assert result_path == output_path
        assert output_path.exists()
        assert output_path.is_file()

        # Verify it's a valid PNG
        img = Image.open(output_path)
        assert img.format == "PNG"
        assert img.size == (200, 200)

    def test_generate_avatar_file_with_random_colors(
        self, generator: AvatarGenerator, tmp_path: Path
    ) -> None:
        """Test avatar file generation with random colors."""
        output_path = tmp_path / "avatar_random.png"
        result_path = generator.generate_avatar(
            name="Alice Smith",
            size=150,
            style="rounded",
            bg_color="random",
            text_color="random",
            output_path=output_path,
        )

        assert result_path == output_path
        assert output_path.exists()

        # Verify it's a valid PNG
        img = Image.open(output_path)
        assert img.format == "PNG"
        assert img.size == (150, 150)

    def test_generate_avatar_file_with_hex_colors(
        self, generator: AvatarGenerator, tmp_path: Path
    ) -> None:
        """Test avatar file generation with custom hex colors."""
        output_path = tmp_path / "avatar_hex.png"
        result_path = generator.generate_avatar(
            name="Bob Johnson",
            size=200,
            style="square",
            bg_color="#E57373",
            text_color="#000000",
            output_path=output_path,
        )

        assert result_path == output_path
        assert output_path.exists()

        # Verify it's a valid PNG
        img = Image.open(output_path)
        assert img.format == "PNG"
