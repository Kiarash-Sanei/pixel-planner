"""Shrinks a picture the way the site does in the browser, for agents, which can't."""

import base64
import binascii
import io

from PIL import Image, ImageOps, UnidentifiedImageError

from .problem import Problem

SIDE = 256
MAX_BYTES = 3_000_000
MAX_PIXELS = 50_000_000
BEHIND = "#1c211d"  # Behind transparent pictures; JPEG has no transparency.


def small_jpeg(encoded):
    """A square JPEG from the middle of a base64 picture."""
    try:
        data = base64.b64decode(encoded.partition(",")[2] if encoded.startswith("data:") else encoded, validate=True)
    except (ValueError, binascii.Error):
        raise Problem("`image` must be the picture itself in base64, not an address.")
    if len(data) > MAX_BYTES:
        raise Problem("That picture is too large. Send one under 3 MB.")
    try:
        picture = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP", "GIF"])
        if picture.width * picture.height > MAX_PIXELS:
            raise Problem("That picture has too many pixels.")
        picture = ImageOps.exif_transpose(picture).convert("RGBA")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise Problem("Send a JPEG, PNG, WebP or GIF picture.")
    square = ImageOps.fit(picture, (SIDE, SIDE), Image.Resampling.LANCZOS)
    flat = Image.new("RGB", square.size, BEHIND)
    flat.paste(square, mask=square.getchannel("A"))
    out = io.BytesIO()
    flat.save(out, "JPEG", quality=88)
    return out.getvalue()
