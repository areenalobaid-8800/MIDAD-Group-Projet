
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math


# =========================================================
# MIDAD - Category Cover Generator
# =========================================================

BASE_DIR = Path(__file__).resolve().parent
COVERS_DIR = BASE_DIR / "assets" / "covers"

COVERS_DIR.mkdir(parents=True, exist_ok=True)

WIDTH = 600
HEIGHT = 800

WHITE = "#FFFFFF"

COVERS = [
    ("fiction_literature", "Fiction & Literature", "#986779", "book"),
    ("history_geography", "History & Geography", "#A38A61", "globe"),
    ("science_mathematics", "Science & Mathematics", "#537D9B", "atom"),
    ("technology_engineering", "Technology & Engineering", "#2D8C87", "chip"),
    ("medicine_health", "Medicine & Health", "#658B73", "medical"),
    ("business_economics", "Business & Economics", "#52677F", "chart"),
    ("psychology_philosophy", "Psychology & Philosophy", "#86729E", "brain"),
    ("religion_education", "Religion & Education", "#8C9471", "education"),
    ("arts_languages", "Arts & Languages", "#BB8B78", "palette"),
    ("general_reference", "General & Reference", "#788791", "library"),
    ("test_bank", "Test Banks", "#42546D", "clipboard"),
    ("default", "Book Collection", "#172B4D", "book"),
]


# =========================================================
# Font Loader
# =========================================================

def load_font(size, bold=False):

    font_paths = [
        "C:/Windows/Fonts/arialbd.ttf" if bold
        else "C:/Windows/Fonts/arial.ttf",

        "DejaVuSans-Bold.ttf" if bold
        else "DejaVuSans.ttf",
    ]

    for font_path in font_paths:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            continue

    return ImageFont.load_default(size=size)


# =========================================================
# Centered Text
# =========================================================

def centered_text(draw, text, y, font, color=WHITE):

    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]

    x = (WIDTH - text_width) / 2 - bbox[0]

    draw.text(
        (x, y),
        text,
        font=font,
        fill=color
    )


# =========================================================
# Category Title
# =========================================================

def draw_category_title(draw, title):

    font = load_font(36, bold=True)

    if " & " in title:
        first, second = title.split(" & ", 1)

        centered_text(draw, first + " &", 555, font)
        centered_text(draw, second, 605, font)

    else:
        centered_text(draw, title, 580, font)


# =========================================================
# Category Icons
# =========================================================

def draw_icon(image, icon_type):

    draw = ImageDraw.Draw(image)

    color = WHITE
    line_width = 8

    # Open Book
    if icon_type == "book":

        draw.line(
            [(300, 455), (300, 325)],
            fill=color,
            width=line_width
        )

        draw.polygon(
            [(300, 325), (220, 300), (165, 320),
             (165, 440), (220, 420), (300, 455)],
            outline=color,
            width=line_width
        )

        draw.polygon(
            [(300, 325), (380, 300), (435, 320),
             (435, 440), (380, 420), (300, 455)],
            outline=color,
            width=line_width
        )

    # Globe
    elif icon_type == "globe":

        draw.ellipse(
            (200, 280, 400, 480),
            outline=color,
            width=line_width
        )

        draw.ellipse(
            (255, 280, 345, 480),
            outline=color,
            width=line_width
        )

        for y in [330, 380, 430]:

            half_width = math.sqrt(
                100 ** 2 - (y - 380) ** 2
            )

            draw.line(
                (300 - half_width, y,
                 300 + half_width, y),
                fill=color,
                width=5
            )

    # Atom
    elif icon_type == "atom":

        for angle in [0, 60, 120]:

            orbit = Image.new(
                "RGBA", (280, 280), (0, 0, 0, 0)
            )

            orbit_draw = ImageDraw.Draw(orbit)

            orbit_draw.ellipse(
                (20, 95, 260, 185),
                outline=color,
                width=7
            )

            orbit = orbit.rotate(
                angle,
                resample=Image.Resampling.BICUBIC
            )

            image.paste(
                orbit,
                (160, 240),
                orbit
            )

        draw.ellipse(
            (285, 365, 315, 395),
            fill=color
        )

    # Technology Chip
    elif icon_type == "chip":

        draw.rounded_rectangle(
            (220, 300, 380, 460),
            radius=20,
            outline=color,
            width=line_width
        )

        draw.rectangle(
            (260, 340, 340, 420),
            outline=color,
            width=6
        )

        for position in [240, 280, 320, 360]:

            draw.line(
                (position, 270, position, 300),
                fill=color,
                width=7
            )

            draw.line(
                (position, 460, position, 490),
                fill=color,
                width=7
            )

            draw.line(
                (190, position + 60,
                 220, position + 60),
                fill=color,
                width=7
            )

            draw.line(
                (380, position + 60,
                 410, position + 60),
                fill=color,
                width=7
            )

    # Medical Cross
    elif icon_type == "medical":

        draw.rounded_rectangle(
            (265, 280, 335, 480),
            radius=12,
            fill=color
        )

        draw.rounded_rectangle(
            (200, 345, 400, 415),
            radius=12,
            fill=color
        )

    # Business Chart
    elif icon_type == "chart":

        draw.line(
            [(190, 280), (190, 470), (420, 470)],
            fill=color,
            width=line_width
        )

        bars = [
            (220, 390, 260, 455),
            (285, 345, 325, 455),
            (350, 295, 390, 455)
        ]

        for bar in bars:

            draw.rounded_rectangle(
                bar,
                radius=6,
                fill=color
            )

    # Psychology Brain
    elif icon_type == "brain":

        circles = [
            (205, 300, 300, 390),
            (300, 300, 395, 390),
            (185, 355, 285, 445),
            (315, 355, 415, 445),
            (220, 400, 300, 480),
            (300, 400, 380, 480)
        ]

        for circle in circles:

            draw.ellipse(
                circle,
                outline=color,
                width=7
            )

        draw.line(
            (300, 300, 300, 480),
            fill=color,
            width=7
        )

    # Graduation Cap
    elif icon_type == "education":

        draw.polygon(
            [(150, 340), (300, 280),
             (450, 340), (300, 400)],
            outline=color,
            width=line_width
        )

        draw.line(
            [(220, 375), (220, 430),
             (300, 460), (380, 430),
             (380, 375)],
            fill=color,
            width=line_width
        )

        draw.line(
            [(450, 340), (450, 430)],
            fill=color,
            width=6
        )

    # Art Palette
    elif icon_type == "palette":

        draw.ellipse(
            (190, 280, 410, 480),
            outline=color,
            width=line_width
        )

        dots = [
            (235, 325),
            (295, 310),
            (350, 335),
            (230, 390),
            (285, 435)
        ]

        for x, y in dots:

            draw.ellipse(
                (x - 13, y - 13,
                 x + 13, y + 13),
                fill=color
            )

        draw.ellipse(
            (345, 390, 385, 430),
            outline=color,
            width=6
        )

    # Library Books
    elif icon_type == "library":

        for x, top in [(190, 300), (270, 280), (350, 320)]:

            draw.rounded_rectangle(
                (x, top, x + 60, 460),
                radius=7,
                outline=color,
                width=7
            )

            draw.line(
                (x + 12, top + 35,
                 x + 48, top + 35),
                fill=color,
                width=5
            )

        draw.line(
            (170, 475, 430, 475),
            fill=color,
            width=line_width
        )

    # Test Bank Clipboard
    elif icon_type == "clipboard":

        draw.rounded_rectangle(
            (210, 290, 390, 480),
            radius=15,
            outline=color,
            width=line_width
        )

        draw.rounded_rectangle(
            (255, 270, 345, 315),
            radius=10,
            fill=color
        )

        for y in [350, 400, 450]:

            draw.line(
                [(230, y), (240, y + 10),
                 (255, y - 10)],
                fill=color,
                width=5
            )

            draw.line(
                (275, y, 365, y),
                fill=color,
                width=5
            )


# =========================================================
# Generate Individual Cover
# =========================================================

def generate_cover(filename, title, background, icon_type):

    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
        background
    )

    draw = ImageDraw.Draw(image)

    # Decorative border
    draw.rounded_rectangle(
        (25, 25, WIDTH - 25, HEIGHT - 25),
        radius=25,
        outline="#E8E8E8",
        width=3
    )

    # MIDAD branding
    centered_text(
        draw,
        "MIDAD",
        75,
        load_font(62, bold=True)
    )

    centered_text(
        draw,
        "UNIVERSITY LIBRARY",
        155,
        load_font(22)
    )

    # Decorative divider
    draw.line(
        (120, 215, 480, 215),
        fill=WHITE,
        width=2
    )

    # Category icon
    draw_icon(image, icon_type)

    # Category title
    draw_category_title(draw, title)

    # Footer
    draw.line(
        (120, 685, 480, 685),
        fill=WHITE,
        width=2
    )

    centered_text(
        draw,
        "BOOK COLLECTION",
        710,
        load_font(22)
    )

    # Save cover
    output_path = COVERS_DIR / f"{filename}.png"

    image.save(output_path, format="PNG")

    print(f"Created: {output_path.name}")


# =========================================================
# Main
# =========================================================

def main():

    print("=" * 50)
    print("MIDAD - Generating Category Covers")
    print("=" * 50)

    for filename, title, background, icon_type in COVERS:

        generate_cover(
            filename,
            title,
            background,
            icon_type
        )

    print("=" * 50)
    print(f"Successfully generated {len(COVERS)} covers!")
    print(f"Location: {COVERS_DIR}")
    print("=" * 50)


if __name__ == "__main__":
    main()
