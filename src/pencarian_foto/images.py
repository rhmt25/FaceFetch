"""Dekode gambar dan pratinjau tanpa mengubah foto sumber."""

from io import BytesIO


def decode(data, max_pixels=60_000_000):
    from PIL import Image, ImageOps
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except ImportError:
        pass
    with Image.open(BytesIO(data)) as image:
        if image.width * image.height > max_pixels:
            raise ValueError("Foto melebihi batas piksel yang ditetapkan.")
        return ImageOps.exif_transpose(image).convert("RGB")


def thumbnail(data, size=(320, 240), box=None):
    image = decode(data)
    if box:
        from PIL import ImageDraw
        ImageDraw.Draw(image).rectangle(box, outline="lime", width=max(2, image.width // 350))
    image.thumbnail(size)
    out = BytesIO()
    image.save(out, format="JPEG", quality=85)
    return out.getvalue()
