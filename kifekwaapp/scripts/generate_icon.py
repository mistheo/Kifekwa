#!/usr/bin/env python3
"""Génère l'icône K? pour Kifekwa? dans le style néo-brutalisme."""
from PIL import Image, ImageDraw, ImageFont
import os

def generate_icon(size=1024, output_dir="assets/icon"):
    """Génère icon.png et icon-foreground.png."""
    os.makedirs(output_dir, exist_ok=True)

    # Couleurs
    hot_pink = (255, 175, 204)  # #FFAFCC
    border_color = (26, 26, 46)  # #1A1A2E

    # === ICON PRINCIPALE ===
    img = Image.new('RGBA', (size, size), hot_pink)
    draw = ImageDraw.Draw(img)

    # Rectangle intérieur avec coins arrondis
    margin = int(size * 0.08)
    corner_radius = int(size * 0.08)
    rect_box = (margin, margin, size - margin - int(size * 0.03), size - margin - int(size * 0.03))

    # Ombre décalée (style néo-brutalisme)
    shadow_offset = int(size * 0.03)
    shadow_box = (rect_box[0] + shadow_offset, rect_box[1] + shadow_offset,
                  rect_box[2] + shadow_offset, rect_box[3] + shadow_offset)
    draw.rounded_rectangle(shadow_box, radius=corner_radius, fill=border_color)

    # Rectangle principal
    draw.rounded_rectangle(rect_box, radius=corner_radius, fill=hot_pink, outline=border_color, width=int(size * 0.025))

    # Texte "K?"
    font_size = int(size * 0.45)
    font = None
    font_paths = [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/TTF/LiberationSans-Bold.ttf",
        "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ]

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                font = ImageFont.truetype(font_path, font_size)
                break
            except:
                continue

    if font is None:
        font = ImageFont.load_default()
        print("⚠ Police par défaut utilisée (résultat peut être différent)")

    text = "K?"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    text_x = (size - text_width) // 2
    text_y = (size - text_height) // 2 - int(size * 0.05)

    draw.text((text_x, text_y), text, fill=border_color, font=font)

    # Sauvegarder
    img.save(f"{output_dir}/icon.png")
    print(f"✓ {output_dir}/icon.png généré ({size}x{size})")

    # === FOREGROUND POUR ADAPTIVE ICON (Android) ===
    # Même chose mais avec fond transparent et plus petit pour la safe zone
    fg_img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    fg_draw = ImageDraw.Draw(fg_img)

    # Safe zone pour adaptive icon (66% du centre)
    safe_margin = int(size * 0.17)
    safe_rect = (safe_margin, safe_margin, size - safe_margin - int(size * 0.02), size - safe_margin - int(size * 0.02))
    safe_shadow = (safe_rect[0] + shadow_offset//2, safe_rect[1] + shadow_offset//2,
                   safe_rect[2] + shadow_offset//2, safe_rect[3] + shadow_offset//2)

    fg_draw.rounded_rectangle(safe_shadow, radius=corner_radius, fill=border_color)
    fg_draw.rounded_rectangle(safe_rect, radius=corner_radius, fill=hot_pink, outline=border_color, width=int(size * 0.02))

    # Texte plus petit
    fg_font_size = int(size * 0.35)
    fg_font = None

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                fg_font = ImageFont.truetype(font_path, fg_font_size)
                break
            except:
                continue

    if fg_font is None:
        fg_font = ImageFont.load_default()

    fg_bbox = fg_draw.textbbox((0, 0), text, font=fg_font)
    fg_text_x = (size - (fg_bbox[2] - fg_bbox[0])) // 2
    fg_text_y = (size - (fg_bbox[3] - fg_bbox[1])) // 2 - int(size * 0.03)
    fg_draw.text((fg_text_x, fg_text_y), text, fill=border_color, font=fg_font)

    fg_img.save(f"{output_dir}/icon-foreground.png")
    print(f"✓ {output_dir}/icon-foreground.png généré ({size}x{size})")

if __name__ == "__main__":
    generate_icon()
