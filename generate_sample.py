"""Script to generate sample cover images for testing steganography."""

import os
from PIL import Image, ImageDraw


def generate_sample_images(output_dir: str = "sample_images"):
    """Generates sample test PNG images of different resolutions and patterns."""
    os.makedirs(output_dir, exist_ok=True)

    # 1. Gradient Cover (512x512)
    img_gradient = Image.new("RGB", (512, 512))
    for x in range(512):
        for y in range(512):
            r = int((x / 512.0) * 255)
            g = int((y / 512.0) * 255)
            b = int(((x + y) / 1024.0) * 255)
            img_gradient.putpixel((x, y), (r, g, b))
    gradient_path = os.path.join(output_dir, "sample_gradient.png")
    img_gradient.save(gradient_path)
    print(f"[+] Created: {gradient_path} (512x512, Capacity ~96 KB)")

    # 2. Geometric Artwork Cover (400x300)
    img_art = Image.new("RGB", (400, 300), color=(240, 240, 245))
    draw = ImageDraw.Draw(img_art)
    draw.rectangle([50, 50, 350, 250], fill=(70, 130, 180), outline=(25, 25, 112), width=3)
    draw.ellipse([120, 80, 280, 220], fill=(220, 20, 60), outline=(139, 0, 0), width=2)
    draw.polygon([(200, 90), (140, 210), (260, 210)], fill=(255, 215, 0))
    art_path = os.path.join(output_dir, "sample_art.png")
    img_art.save(art_path)
    print(f"[+] Created: {art_path} (400x300, Capacity ~45 KB)")

    # 3. Small Badge Icon (128x128 RGBA)
    img_icon = Image.new("RGBA", (128, 128), color=(0, 0, 0, 0))
    draw_icon = ImageDraw.Draw(img_icon)
    draw_icon.ellipse([10, 10, 118, 118], fill=(46, 204, 113, 255), outline=(39, 174, 96, 255), width=4)
    icon_path = os.path.join(output_dir, "sample_icon.png")
    img_icon.save(icon_path)
    print(f"[+] Created: {icon_path} (128x128 RGBA, Capacity ~6 KB)")


if __name__ == "__main__":
    generate_sample_images()
