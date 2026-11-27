"""Turn any portrait photo into the avatar used by the app.

Usage (from the project folder):
    python assets/prepare_avatar.py path/to/photo.jpg
    python assets/prepare_avatar.py photo.jpg --top 0.05   # shift the crop up/down

It center-crops the photo to a square around the head, resizes it to 512x512,
and saves it as assets/avatar.png, which is the file config.AVATAR_PATH points to.

Where to get a photo you're allowed to use:
  * An AI-generated face (no real person's likeness, so no consent issues).
  * A stock photo whose license covers research use and has a model release.
  Don't use a photo of a real person without their permission.
"""

import argparse
import os

from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo", help="input image (jpg/png/webp)")
    ap.add_argument("--top", type=float, default=0.0,
                    help="where the square crop starts, as a fraction of the image height "
                         "(0 = top edge; only used for portrait-shaped photos)")
    ap.add_argument("--out", default=os.path.join(HERE, "avatar.png"))
    args = ap.parse_args()

    # exif_transpose fixes phone photos that would otherwise appear rotated
    img = ImageOps.exif_transpose(Image.open(args.photo)).convert("RGB")
    w, h = img.size
    side = min(w, h)

    if h > w:
        # Portrait photo: keep the full width; the head is usually near the top
        top = int(min(max(args.top, 0.0), 1.0) * (h - side))
        box = (0, top, side, top + side)
    else:
        # Landscape or square photo: crop horizontally around the center
        left = (w - side) // 2
        box = (left, 0, left + side, side)

    img.crop(box).resize((512, 512), Image.LANCZOS).save(args.out)
    print(f"Saved {args.out}. Check it, then run `streamlit run app.py`.")


if __name__ == "__main__":
    main()
