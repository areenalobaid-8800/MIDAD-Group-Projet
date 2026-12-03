
from pathlib import Path
from PIL import Image, ImageTk, ImageOps, ImageDraw


# =========================================================
# MIDAD - Cover Manager
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
COVERS_DIR = BASE_DIR / "assets" / "covers"

DEFAULT_COVER = COVERS_DIR / "default.png"
TEST_BANK_COVER = COVERS_DIR / "test_bank.png"

DEFAULT_SIZE = (120, 160)


# =========================================================
# Category Cover Mapping
# =========================================================

CATEGORY_COVERS = {
    1: "fiction_literature.png",
    2: "history_geography.png",
    3: "science_mathematics.png",
    4: "technology_engineering.png",
    5: "medicine_health.png",
    6: "business_economics.png",
    7: "psychology_philosophy.png",
    8: "religion_education.png",
    9: "arts_languages.png",
    10: "general_reference.png",
}


CATEGORY_NAME_COVERS = {
    "fiction & literature": "fiction_literature.png",
    "history & geography": "history_geography.png",
    "science & mathematics": "science_mathematics.png",
    "technology & engineering": "technology_engineering.png",
    "medicine & health": "medicine_health.png",
    "business & economics": "business_economics.png",
    "psychology & philosophy": "psychology_philosophy.png",
    "religion & education": "religion_education.png",
    "arts & languages": "arts_languages.png",
    "general & reference": "general_reference.png",
}


# =========================================================
# Validate Image
# =========================================================

def is_valid_image(image_path):

    try:
        path = Path(image_path)

        if not path.is_file():
            return False

        with Image.open(path) as image:
            image.verify()

        return True

    except (OSError, ValueError, TypeError):
        return False


# =========================================================
# Resolve Custom Cover Path
# =========================================================

def resolve_custom_cover(cover_image):

    if not isinstance(cover_image, str):
        return None

    cover_image = cover_image.strip()

    if not cover_image:
        return None

    path = Path(cover_image)

    if not path.is_absolute():
        path = BASE_DIR / path

    if is_valid_image(path):
        return path

    return None


# =========================================================
# Detect Test Bank
# =========================================================

def is_test_bank(book):

    if not isinstance(book, dict):
        return False

    test_bank_flag = book.get("Is_Test_Bank")

    if test_bank_flag is not None:
        return str(test_bank_flag).strip().lower() in (
            "1",
            "true",
            "yes"
        )

    if book.get("Test_Bank_ID"):
        return True

    # Fallback for book records without a Test Bank flag
    title = str(book.get("Title") or "").strip().lower()

    return title.endswith("test bank")


# =========================================================
# Get Category Cover
# =========================================================

def get_category_cover(book):

    if not isinstance(book, dict):
        return None

    category_id = book.get("Category_ID")

    try:
        category_id = int(category_id)
    except (TypeError, ValueError):
        category_id = None

    filename = CATEGORY_COVERS.get(category_id)

    if filename:
        path = COVERS_DIR / filename

        if is_valid_image(path):
            return path

    # Fallback using the category name
    category_name = str(
        book.get("Category_Name") or ""
    ).strip().lower()

    filename = CATEGORY_NAME_COVERS.get(category_name)

    if filename:
        path = COVERS_DIR / filename

        if is_valid_image(path):
            return path

    return None


# =========================================================
# Get Appropriate Book Cover Path
# =========================================================

def get_cover_path(book):

    if not isinstance(book, dict):
        return DEFAULT_COVER

    # Priority 1: Custom book cover
    custom_cover = resolve_custom_cover(
        book.get("Cover_Image")
    )

    if custom_cover is not None:
        return custom_cover

    # Priority 2: Test Bank cover
    if is_test_bank(book):

        if is_valid_image(TEST_BANK_COVER):
            return TEST_BANK_COVER

    # Priority 3: Category cover
    category_cover = get_category_cover(book)

    if category_cover is not None:
        return category_cover

    # Priority 4: Default MIDAD cover
    return DEFAULT_COVER


# =========================================================
# Create Emergency Fallback Image
# =========================================================

def create_fallback_image(size=DEFAULT_SIZE):

    width, height = size

    image = Image.new(
        "RGB",
        (width, height),
        "#172B4D"
    )

    draw = ImageDraw.Draw(image)

    margin = max(2, min(width, height) // 20)

    draw.rectangle(
        (
            margin,
            margin,
            width - margin - 1,
            height - margin - 1
        ),
        outline="#FFFFFF",
        width=2
    )

    draw.text(
        (width // 2, height // 2),
        "MIDAD",
        fill="#FFFFFF",
        anchor="mm"
    )

    return image


# =========================================================
# Load Cover as PIL Image
# =========================================================

def load_cover_image(book, size=DEFAULT_SIZE):

    if (
        not isinstance(size, (tuple, list))
        or len(size) != 2
        or any(type(value) is not int or value <= 0
               for value in size)
    ):
        raise ValueError(
            "Cover size must contain two positive integers."
        )

    size = tuple(size)

    cover_path = get_cover_path(book)

    for path in (cover_path, DEFAULT_COVER):

        try:
            with Image.open(path) as image:

                image = ImageOps.exif_transpose(image)

                image = image.convert("RGB")

                image = ImageOps.pad(
                    image,
                    size,
                    method=Image.Resampling.LANCZOS,
                    color="#F5F7FA"
                )

                return image

        except (OSError, ValueError):
            continue

    return create_fallback_image(size)


# =========================================================
# Load Cover for Tkinter
# =========================================================

def load_cover_photo(book, size=DEFAULT_SIZE, master=None):

    image = load_cover_image(book, size)

    return ImageTk.PhotoImage(
        image,
        master=master
    )


# =========================================================
# Display Cover on Existing Tkinter Label
# =========================================================

def set_cover_on_label(label, book, size=DEFAULT_SIZE):

    photo = load_cover_photo(
        book,
        size,
        master=label
    )

    label.configure(image=photo)

    # Keep a reference to prevent garbage collection
    label.image = photo

    return photo
