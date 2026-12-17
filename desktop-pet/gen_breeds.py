# -*- coding: utf-8 -*-
"""
把 v3 扁平矢量风格图批量转成各品种帧。
简化策略：idle/sit/walk1/walk2 都用坐姿图（walk 时由程序做抖动），
type_0~3 用坐姿/抬爪图。
输出到 assets/frames/{breed}/
"""
import os
from collections import deque
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
CATS = os.path.join(HERE, "assets", "cats")
FRAMES = os.path.join(HERE, "assets", "frames")

# 品种 -> 坐姿图、抬左爪图、抬右爪图
BREED_IMAGES = {
    "cow":     "v4_cow.jpg",
    "black":   "v4_black.jpg",
    "siamese": "v4_siamese.jpg",
    "orange": "v4_orange.jpg",
    "dog":     "v4_dog.jpg",
    "ragdoll": "v4_ragdoll.jpg",
    "bengal":  "v4_bengal.jpg",
    "tabby":   "v4_tabby.jpg",
}

SIZES = {"small": 64, "medium": 90, "large": 128}
SCALE_TAGS = {"s100": 1.0, "s125": 1.25, "s150": 1.5, "s175": 1.75, "s200": 2.0, "s250": 2.5, "s300": 3.0}
CANVAS_H = 300
POSES = ("idle", "walk1", "walk2", "sit")


def remove_white_bg(img, white_thresh=235):
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    visited = [[False] * h for _ in range(w)]
    queue = deque()
    for x in range(w):
        queue.append((x, 0)); queue.append((x, h - 1))
    for y in range(h):
        queue.append((0, y)); queue.append((w - 1, y))
    while queue:
        x, y = queue.popleft()
        if x < 0 or x >= w or y < 0 or y >= h: continue
        if visited[x][y]: continue
        visited[x][y] = True
        r, g, b, a = pixels[x, y]
        if r >= white_thresh and g >= white_thresh and b >= white_thresh:
            pixels[x, y] = (r, g, b, 0)
            queue.append((x + 1, y)); queue.append((x - 1, y))
            queue.append((x, y + 1)); queue.append((x, y - 1))
    return img.filter(ImageFilter.GaussianBlur(radius=0.5))


def trim(img, padding=10):
    bbox = img.getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        x0 = max(0, x0 - padding); y0 = max(0, y0 - padding)
        x1 = min(img.width, x1 + padding); y1 = min(img.height, y1 + padding)
        return img.crop((x0, y0, x1, y1))
    return img


def normalize(img):
    ratio = CANVAS_H / img.height
    new_w = int(round(img.width * ratio))
    return img.resize((new_w, CANVAS_H), Image.LANCZOS)


def process_breed(breed, sitting_path):
    out_dir = os.path.join(FRAMES, breed)
    os.makedirs(out_dir, exist_ok=True)

    # 处理坐姿图（去掉白背景，裁剪，统一高度）
    sitting = Image.open(os.path.join(CATS, sitting_path))
    sitting = remove_white_bg(sitting)
    sitting = trim(sitting)
    sitting = normalize(sitting)

    # 统一画布宽度
    canvas_w = max(sitting.width, CANVAS_H)

    def center(img):
        c = Image.new("RGBA", (canvas_w, CANVAS_H), (0, 0, 0, 0))
        ox = (canvas_w - img.width) // 2
        c.paste(img, (ox, 0), img)
        return c

    sitting_c = center(sitting)

    # type 帧：4个姿势都用坐姿图（简化，程序会做呼吸动画）
    type_imgs = [sitting_c, sitting_c, sitting_c, sitting_c]

    count = 0
    for size_name, base_px in SIZES.items():
        for tag, scale in SCALE_TAGS.items():
            target_h = int(round(base_px * scale))
            ratio = target_h / CANVAS_H
            target_w = int(round(canvas_w * ratio))

            # cat_{pose}_{dir}_{size}_{scale}.png
            for pose in POSES:
                # 所有 pose 都用坐姿图（walk 由程序抖动）
                img = sitting_c.resize((target_w, target_h), Image.LANCZOS)
                for d in ("left", "right"):
                    out = os.path.join(out_dir, f"cat_{pose}_{d}_{size_name}_{tag}.png")
                    img.save(out)
                    count += 1

            # type_{i}_{size}_{scale}.png
            for i, im in enumerate(type_imgs):
                img = im.resize((target_w, target_h), Image.LANCZOS)
                out = os.path.join(out_dir, f"type_{i}_{size_name}_{tag}.png")
                img.save(out)
                count += 1

    print(f"{breed}: {count} 张 -> {out_dir}")


def main():
    for breed, sitting in BREED_IMAGES.items():
        try:
            process_breed(breed, sitting)
        except Exception as e:
            print(f"{breed} 失败: {e}")
    print("[完成]")


if __name__ == "__main__":
    main()
