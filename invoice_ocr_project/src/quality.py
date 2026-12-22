"""Blur detection, used only to explain scans that already failed to read."""
from PIL import Image, ImageChops, ImageFilter, ImageStat

BLUR_THRESHOLD = 250.0  # calibrated on the small synthetic set; tune for real scans


def sharpness(image_path) -> float:
    gray = Image.open(image_path).convert("L")
    background = Image.new("L", gray.size, gray.getpixel((0, 0)))
    box = ImageChops.difference(gray, background).point(lambda p: 255 if p > 20 else 0).getbbox()
    if box:  # ignore empty margins
        gray = gray.crop(box)
    laplacian = ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], 1, 128)
    return ImageStat.Stat(gray.filter(laplacian)).var[0]


def is_blurry(image_path) -> bool:
    try:
        return sharpness(image_path) < BLUR_THRESHOLD
    except OSError:
        return False
