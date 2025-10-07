from PIL import Image, ImageDraw
import os


def ensure_dir(path: str) -> None:
    if not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)


def draw_ambulance(width: int = 60, height: int = 30) -> Image.Image:
    # Canvas with transparent background
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Body (white rounded rectangle)
    body_margin = 2
    body = [body_margin, body_margin, width - body_margin, height - body_margin]
    d.rounded_rectangle(body, radius=6, fill=(245, 245, 245, 255), outline=(50, 50, 50, 255), width=2)

    # Windows (light blue)
    win_w = int(width * 0.18)
    win_h = int(height * 0.35)
    win_y = int(height * 0.18)
    win_gap = int(width * 0.04)
    win_x1 = body[0] + int(width * 0.18)
    for i in range(2):
        x0 = win_x1 + i * (win_w + win_gap)
        y0 = win_y
        x1 = x0 + win_w
        y1 = y0 + win_h
        d.rectangle([x0, y0, x1, y1], fill=(180, 220, 255, 255), outline=(80, 80, 80, 255))

    # Red stripe
    stripe_h = max(3, height // 6)
    stripe_y = height // 2 - stripe_h // 2
    d.rectangle([body[0] + 6, stripe_y, body[2] - 6, stripe_y + stripe_h], fill=(200, 0, 0, 255))

    # Red cross
    cx = int(width * 0.75)
    cy = height // 2
    arm = max(3, height // 6)
    len_arm = max(6, height // 3)
    d.rectangle([cx - arm, cy - len_arm, cx + arm, cy + len_arm], fill=(200, 0, 0, 255))
    d.rectangle([cx - len_arm, cy - arm, cx + len_arm, cy + arm], fill=(200, 0, 0, 255))

    # Lights (blue/red)
    light_w = max(3, width // 12)
    d.rectangle([body[0] + 6, body[1] + 2, body[0] + 6 + light_w, body[1] + 2 + 4], fill=(0, 102, 204, 255))
    d.rectangle([body[0] + 6 + light_w + 2, body[1] + 2, body[0] + 6 + 2 * light_w + 2, body[1] + 2 + 4], fill=(220, 30, 30, 255))

    # Wheels
    wheel_r = max(3, height // 5)
    y_w = height - wheel_r - 2
    d.ellipse([int(width * 0.25) - wheel_r, y_w - wheel_r, int(width * 0.25) + wheel_r, y_w + wheel_r], fill=(30, 30, 30, 255))
    d.ellipse([int(width * 0.75) - wheel_r, y_w - wheel_r, int(width * 0.75) + wheel_r, y_w + wheel_r], fill=(30, 30, 30, 255))

    return img


def save_all_directions(base_images_dir: str = "images") -> None:
    directions = ["right", "down", "left", "up"]
    sprite = draw_ambulance()
    for dir_name in directions:
        out_dir = os.path.join(base_images_dir, dir_name)
        ensure_dir(out_dir)
        out_path = os.path.join(out_dir, "ambulance.png")
        sprite.save(out_path)
        print(f"Saved: {out_path}")


if __name__ == "__main__":
    save_all_directions()

