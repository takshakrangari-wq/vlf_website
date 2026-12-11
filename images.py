"""
images.py - Photo handling with Pillow.

Every uploaded photo is:
  1. checked: it must really be a JPG, PNG or WEBP image (not a renamed file)
     and not absurdly large in pixels ("decompression bomb" protection)
  2. turned the right way up (phones store rotation in EXIF data)
  3. shrunk so its longest side is at most MAX_PHOTO_SIDE pixels
  4. saved as a compressed JPEG with a random name, WITHOUT the EXIF data
     (which can contain the GPS location where the photo was taken)

A 4 MB phone photo usually ends up around 150-300 KB.
"""
import io
import os
import uuid
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_PHOTO_SIDE = 1600        # pixels, longest side
JPEG_QUALITY = 80            # 1-95: 80 looks the same but is much smaller
MAX_PIXELS = 40_000_000      # refuse images bigger than 40 megapixels
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

Image.MAX_IMAGE_PIXELS = MAX_PIXELS


class BadImage(ValueError):
    """The upload is not a usable photo. The message is safe to show."""


def _open(stream):
    """Open an image safely. Raises BadImage with a friendly message.
    Pillow gets its own in-memory copy of the bytes (max 5 MB), so closing
    the image never closes the uploaded file itself."""
    stream.seek(0)
    data = io.BytesIO(stream.read())
    stream.seek(0)
    try:
        with warnings.catch_warnings():
            # Pillow only WARNS about very large images; treat that as an error
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(data)
            if image.format not in ALLOWED_FORMATS:
                raise BadImage("Only JPG, PNG or WEBP images are allowed.")
            if image.width * image.height > MAX_PIXELS:
                raise BadImage("That photo is too big. Please choose a smaller one.")
            image.load()   # actually decode it, so broken files fail here
            return image
    except BadImage:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise BadImage("That photo is too big. Please choose a smaller one.")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise BadImage("That file doesn't look like a real image. Please choose a photo.")


def check_image(file_storage):
    """Used by the form: raises BadImage if the upload isn't a real photo."""
    _open(file_storage.stream).close()


def save_compressed_image(file_storage, upload_folder):
    """Compress and save an uploaded photo. Returns the new filename
    (e.g. '3f2a...c1.jpg'), or None if no photo was chosen."""
    if not file_storage or not getattr(file_storage, "filename", ""):
        return None

    image = _open(file_storage.stream)
    try:
        image = ImageOps.exif_transpose(image)          # right way up
        image.thumbnail((MAX_PHOTO_SIDE, MAX_PHOTO_SIDE), Image.Resampling.LANCZOS)

        # JPEG has no transparency: put see-through PNG/WEBP parts on dark grey
        if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
            image = image.convert("RGBA")
            background = Image.new("RGB", image.size, (26, 26, 26))
            background.paste(image, mask=image.getchannel("A"))
            image = background
        elif image.mode != "RGB":
            image = image.convert("RGB")

        filename = f"{uuid.uuid4().hex}.jpg"
        # No exif= argument, so no EXIF/GPS data is written
        image.save(os.path.join(upload_folder, filename), "JPEG",
                   quality=JPEG_QUALITY, optimize=True, progressive=True)
        return filename
    finally:
        image.close()
