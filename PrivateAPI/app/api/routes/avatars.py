"""
Avatar generation API routes.

This module provides endpoints for generating fallback avatars with initials.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.services.avatar_generator import AvatarGenerator

router = APIRouter(prefix="/avatars", tags=["avatars"])


@router.get(
    "/generate",
    response_class=Response,
    summary="Generate avatar with initials",
    description="Generate a fallback avatar image with user initials",
)
async def generate_avatar(
    name: str = Query(..., description="Full name to generate avatar for", min_length=1),
    size: int = Query(200, description="Avatar size in pixels", ge=32, le=512),
    style: Literal["circle", "square", "rounded", "hexagon"] = Query(
        "circle", description="Avatar style"
    ),
    bg_color: str | None = Query(
        None,
        description=(
            "Background color (hex like #FF5733, 'random' for random color, "
            "or leave empty for auto-generated color based on name)."
        ),
        pattern=r"^(#[0-9A-Fa-f]{6}|random)$",
    ),
    text_color: str = Query(
        "#FFFFFF",
        description="Text color for initials (hex like #FFFFFF or 'random')",
        pattern=r"^(#[0-9A-Fa-f]{6}|random)$",
    ),
) -> Response:
    """
    Generate an avatar image with initials.

    Parameters
    ----------
    name : str
        Full name to extract initials from.
    size : int
        Avatar size in pixels (32-512, default: 200).
    style : Literal
        Avatar style (circle, square, rounded, hexagon).
    bg_color : str | None
        Background color (hex like #FF5733, 'random', or None for auto-generated).
        If not provided, color is deterministically generated from name.
    text_color : str
        Text color for initials (hex like #FFFFFF or 'random', default: #FFFFFF).

    Returns
    -------
    Response
        PNG image response.

    Examples
    --------
    GET /avatars/generate?name=John%20Doe&size=150&style=circle
    GET /avatars/generate?name=Alice&size=200&style=rounded&bg_color=%23E57373
    GET /avatars/generate?name=Bob&size=200&bg_color=random&text_color=random
    """
    generator = AvatarGenerator()

    # Generate avatar as bytes
    avatar_bytes = generator.generate_avatar_bytes(
        name=name,
        size=size,
        style=style,
        bg_color=bg_color,
        text_color=text_color,
    )

    return Response(
        content=avatar_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "public, max-age=31536000",  # Cache for 1 year
            "Content-Disposition": f'inline; filename="avatar_{name.replace(" ", "_")}.png"',
        },
    )


@router.get(
    "/generate/{username}",
    response_class=Response,
    summary="Generate avatar for username",
    description="Generate a fallback avatar for a specific username (shorter route)",
)
async def generate_avatar_by_username(
    username: str,
    size: int = Query(200, description="Avatar size in pixels", ge=32, le=512),
    style: Literal["circle", "square", "rounded", "hexagon"] = Query(
        "circle", description="Avatar style"
    ),
    bg_color: str | None = Query(
        None,
        description=(
            "Background color (hex like #FF5733, 'random' for random color, "
            "or leave empty for auto-generated color based on username)."
        ),
        pattern=r"^(#[0-9A-Fa-f]{6}|random)$",
    ),
    text_color: str = Query(
        "#FFFFFF",
        description="Text color for initials (hex like #FFFFFF or 'random')",
        pattern=r"^(#[0-9A-Fa-f]{6}|random)$",
    ),
) -> Response:
    """
    Generate an avatar for a username (simpler route).

    Parameters
    ----------
    username : str
        Username to generate avatar for.
    size : int
        Avatar size in pixels (32-512, default: 200).
    style : Literal
        Avatar style (circle, square, rounded, hexagon).
    bg_color : str | None
        Background color (hex like #FF5733, 'random', or None for auto-generated).
        If not provided, color is deterministically generated from username.
    text_color : str
        Text color for initials (hex like #FFFFFF or 'random', default: #FFFFFF).

    Returns
    -------
    Response
        PNG image response.

    Examples
    --------
    GET /avatars/generate/johndoe?size=150&style=circle
    GET /avatars/generate/alice?size=200&bg_color=%23E57373&text_color=%23000000
    GET /avatars/generate/charlie?size=200&bg_color=random&text_color=random
    """
    generator = AvatarGenerator()

    # Generate avatar as bytes
    avatar_bytes = generator.generate_avatar_bytes(
        name=username,
        size=size,
        style=style,
        bg_color=bg_color,
        text_color=text_color,
    )

    return Response(
        content=avatar_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "public, max-age=31536000",
            "Content-Disposition": f'inline; filename="avatar_{username}.png"',
        },
    )
