"""Turn a photo into a square PNG for the Sudoku palette."""
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

STICKER_SIZE = 256
AVATAR_VERSION = "round-face-v1"


@lru_cache(maxsize=1)
def person_session():
    try:
        from rembg import new_session
    except ImportError as error:
        raise RuntimeError('Install requirements-stickers.txt to remove photo backgrounds.') from error
    return new_session('u2net_human_seg', providers=['CPUExecutionProvider'])


def remove_person_background(photo):
    session = person_session()
    from rembg import remove

    return remove(photo, session=session).convert('RGBA')


@lru_cache(maxsize=1)
def face_detector():
    try:
        from skimage.data import lbp_frontal_face_cascade_filename
        from skimage.feature import Cascade
    except ImportError:
        return None
    return Cascade(lbp_frontal_face_cascade_filename())


def find_face(photo):
    detector = face_detector()
    if detector is None:
        return None
    import numpy as np

    sample = photo.convert('RGB')
    sample.thumbnail((384, 384), Image.Resampling.LANCZOS)
    maximum = min(sample.size)
    if maximum < 24:
        return None
    faces = detector.detect_multi_scale(
        np.asarray(sample), scale_factor=1.2, step_ratio=1,
        min_size=(24, 24), max_size=(maximum, maximum),
    )
    if not faces:
        return None
    face = max(faces, key=lambda box: box['width'] * box['height'])
    scale = photo.width / sample.width
    return (face['c'] * scale, face['r'] * scale,
            face['width'] * scale, face['height'] * scale)


def round_avatar(photo, face=None):
    """Crop around a face or the upper part of a transparent portrait."""
    alpha = photo.getchannel('A')
    bounds = alpha.point(lambda value: 255 if value >= 32 else 0).getbbox()
    if bounds is None:
        raise ValueError('No visible subject was found. Try a clearer photo or keep the background.')

    left, top, right, bottom = bounds
    if face is not None:
        x, y, width, height = face
        center_x, center_y = x + width * .5, y + height * .44
        span = max(width, height) * 1.45
    elif bounds != (0, 0, photo.width, photo.height):
        height = bottom - top
        span = min(right - left, height * .55)
        center_x, center_y = (left + right) / 2, top + span * .52
    else:
        span = min(photo.size)
        center_x, center_y = photo.width / 2, photo.height * .42

    span = max(1, min(round(span), *photo.size))
    x = max(0, min(round(center_x - span / 2), photo.width - span))
    y = max(0, min(round(center_y - span / 2), photo.height - span))
    portrait = photo.crop((x, y, x + span, y + span))
    portrait = portrait.resize((240, 240), Image.Resampling.LANCZOS)

    mask = Image.new('L', (480, 480))
    ImageDraw.Draw(mask).ellipse((0, 0, 479, 479), fill=255)
    mask = mask.resize(portrait.size, Image.Resampling.LANCZOS)
    portrait.putalpha(ImageChops.multiply(portrait.getchannel('A'), mask))

    art = Image.new('RGBA', (STICKER_SIZE, STICKER_SIZE))
    art.paste(portrait, (8, 8))
    outline = Image.new('RGBA', art.size, 'white')
    alpha = art.getchannel('A')
    outline.putalpha(ImageChops.subtract(alpha.filter(ImageFilter.MaxFilter(7)), alpha))
    return Image.alpha_composite(outline, art)


def make_sticker(path, *, remove_background=False):
    with Image.open(path) as source:
        if source.format not in ('PNG', 'JPEG'):
            raise ValueError('Choose a PNG or JPEG image.')
        photo = ImageOps.exif_transpose(source).convert('RGBA')

    if remove_background:
        photo.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
    face = find_face(photo)
    if remove_background:
        photo = remove_person_background(photo)
    return round_avatar(photo, face)
