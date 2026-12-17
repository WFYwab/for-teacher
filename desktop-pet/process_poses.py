# -*- coding: utf-8 -*-
"""
把4张抬爪姿势图处理成 type_0 ~ type_3 透明 PNG，并统一对齐。
- type_0: 用 source_cow_superq.jpg（无键盘底图）
- type_1: pose_type1.jpg（左爪抬起）
- type_2: pose_type2.jpg（右爪抬起）
- type_3: pose_type3.jpg（双爪抬起）
输出到 assets/frames/cow/type_{i}_{size}_{tag}.png
"""
import os
from collections import deque
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
CATS = os.path.join(HERE, "assets", "cats")
FRAMES = os.path.join(HERE, "assets", "frames", "cow")

POSES = [
    os.path.join(CATS, "v3_sitting.jpg"),         # type_0 坐姿（含键盘，会被裁掉）
    os.path.join(CATS, "v3_paw_left.jpg"),        # type_1 左爪抬起
    os.path.join(CATS, "v3_paw_right.jpg"),      # type_2 右爪抬起
    os.path.join(CATS, "v3_paw_left.jpg"),        # type_3 双爪抬起（暂用左爪图，后续可单独生成）
]

SIZES = {"small": 64, "medium": 90, "large": 128}
SCALE_TAGS = {"s100": 1.0, "s125": 1.25, "s150": 1.5, "s175": 1.75, "s200": 2.0, "s250": 2.5, "s300": 3.0}

# 统一画布高度（像素，100%缩放基准）：所有姿势缩放到这个高度，水平居中
CANVAS_H = 300


def remove_white_bg(img, white_thresh=235):
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    visited = [[False] * h for _ in range(w)]
    queue = deque()
    for x in range(w):
        queue.append((x, 0))
        queue.append((x, h - 1))
    for y in range(h):
        queue.append((0, y))
        queue.append((w - 1, y))
    while queue:
        x, y = queue.popleft()
        if x < 0 or x >= w or y < 0 or y >= h:
            continue
        if visited[x][y]:
            continue
        visited[x][y] = True
        r, g, b, a = pixels[x, y]
        if r >= white_thresh and g >= white_thresh and b >= white_thresh:
            pixels[x, y] = (r, g, b, 0)
            queue.append((x + 1, y))
            queue.append((x - 1, y))
            queue.append((x, y + 1))
            queue.append((x, y - 1))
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
    """统一高度到 CANVAS_H，水平居中放在透明画布上（宽取原宽比例）"""
    ratio = CANVAS_H / img.height
    new_w = int(round(img.width * ratio))
    img = img.resize((new_w, CANVAS_H), Image.LANCZOS)
    # 画布宽度按最宽的姿势来，后面统一
    return img


def main():
    normed = []
    for i, path in enumerate(POSES):
        img = Image.open(path)
        img = remove_white_bg(img, white_thresh=235)
        # type_0 坐姿图自带键盘，裁掉底部键盘部分（只保留猫）
        if i == 0:
            w, h = img.size
            img = img.crop((0, 0, w, int(h * 0.72)))
        img = trim(img)
        img = normalize(img)
        normed.append(img)
        print(f"type_{i}: {os.path.basename(path)} -> {img.size}")

    # 所有姿势统一画布宽度 = 最宽的那个
    canvas_w = max(im.width for im in normed)
    canvas_w = max(canvas_w, CANVAS_H)  # 至少正方形

    aligned = []
    for im in normed:
        canvas = Image.new("RGBA", (canvas_w, CANVAS_H), (0, 0, 0, 0))
        ox = (canvas_w - im.width) // 2
        canvas.paste(im, (ox, 0), im)
        aligned.append(canvas)

    # 保存各尺寸 × 各缩放
    os.makedirs(FRAMES, exist_ok=True)
    count = 0
    for size_name, base_px in SIZES.items():
        for tag, scale in SCALE_TAGS.items():
            target_h = int(round(base_px * scale))
            ratio = target_h / CANVAS_H
            target_w = int(round(canvas_w * ratio))
            for i, im in enumerate(aligned):
                resized = im.resize((target_w, target_h), Image.LANCZOS)
                out = os.path.join(FRAMES, f"type_{i}_{size_name}_{tag}.png")
                resized.save(out)
                count += 1
    print(f"[完成] 4 姿势 x 3 尺寸 x 7 缩放 = {count} 张 -> {FRAMES}")


if __name__ == "__main__":
    main()
