# -*- coding: utf-8 -*-
"""
白底猫精灵图处理：
- 从图像四周边缘 flood-fill 抠掉相连的白色背景
- 保留猫身上的白色口鼻区
- 生成左右翻转变体
"""
import os
from collections import deque
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "assets", "cats", "source_cow_superq.jpg")
FRAMES = os.path.join(HERE, "assets", "frames", "cow")

SIZES = {"small": 64, "medium": 90, "large": 128}
SCALE_TAGS = {"s100": 1.0, "s125": 1.25, "s150": 1.5, "s175": 1.75, "s200": 2.0, "s250": 2.5, "s300": 3.0}


def is_near_white(r, g, b, threshold=235):
    return r >= threshold and g >= threshold and b >= threshold


def remove_white_bg(img: Image.Image, white_thresh: int = 235) -> Image.Image:
    """从边缘 flood fill 抠白背景"""
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    visited = [[False] * h for _ in range(w)]
    queue = deque()

    # 从四周边缘所有像素入队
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
        if is_near_white(r, g, b, white_thresh):
            pixels[x, y] = (r, g, b, 0)
            queue.append((x + 1, y))
            queue.append((x - 1, y))
            queue.append((x, y + 1))
            queue.append((x, y - 1))

    return img.filter(ImageFilter.GaussianBlur(radius=0.5))


def trim_to_content(img: Image.Image, padding: int = 15) -> Image.Image:
    bbox = img.getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        x0 = max(0, x0 - padding)
        y0 = max(0, y0 - padding)
        x1 = min(img.width, x1 + padding)
        y1 = min(img.height, y1 + padding)
        return img.crop((x0, y0, x1, y1))
    return img


def make_variants(img: Image.Image) -> dict:
    """生成走路姿势 + 4种打字姿势（只抬爪子，不动身体）"""
    variants = {}
    w, h = img.size

    # idle = 原图
    variants["idle_right"] = img.copy()

    # walk1 = 整体上抬 3px（模拟左脚迈步）
    walk1 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    walk1.paste(img, (0, -3), img)
    variants["walk1_right"] = walk1

    # walk2 = 整体上抬 3px + 右移 2px
    walk2 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    walk2.paste(img, (2, -3), img)
    variants["walk2_right"] = walk2

    # sit = 原图
    variants["sit_right"] = img.copy()

    # 左右翻转
    for key in ["idle_right", "walk1_right", "walk2_right", "sit_right"]:
        variants[key.replace("_right", "_left")] = variants[key].transpose(Image.FLIP_LEFT_RIGHT)

    # ===== 打字姿势（只抬底部爪子，身体不动）=====
    # 爪子大概在图片底部 32% 的区域
    paw_top = int(h * 0.68)  # 爪子区起点
    lift = int(h * 0.08)     # 抬起多少像素

    # 透明图层用于清掉原爪子位置
    def clear_region(im, box):
        layer = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), (0, 0, 0, 0))
        im.paste(layer, (box[0], box[1]), layer)

    # type_0: 双爪放下（原图）
    variants["type_0"] = img.copy()

    # type_1: 左爪抬起（只挪左半部分的爪子区）
    lift_l = img.copy()
    left_paw = lift_l.crop((0, paw_top, w // 2, h))
    clear_region(lift_l, (0, paw_top, w // 2, h))
    lift_l.paste(left_paw, (0, paw_top - lift), left_paw)
    variants["type_1"] = lift_l

    # type_2: 右爪抬起（只挪右半部分的爪子区）
    lift_r = img.copy()
    right_paw = lift_r.crop((w // 2, paw_top, w, h))
    clear_region(lift_r, (w // 2, paw_top, w, h))
    lift_r.paste(right_paw, (w // 2, paw_top - lift), right_paw)
    variants["type_2"] = lift_r

    # type_3: 双爪抬起（左右爪子区都往上抬）
    jump = img.copy()
    left_paw = jump.crop((0, paw_top, w // 2, h))
    right_paw = jump.crop((w // 2, paw_top, w, h))
    clear_region(jump, (0, paw_top, w // 2, h))
    clear_region(jump, (w // 2, paw_top, w, h))
    jump.paste(left_paw, (0, paw_top - lift), left_paw)
    jump.paste(right_paw, (w // 2, paw_top - lift), right_paw)
    variants["type_3"] = jump

    return variants


def save_variants(variants: dict, size_px: int, size_name: str, tag: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    for name, img in variants.items():
        resized = img.resize((size_px, size_px), Image.LANCZOS)
        path = os.path.join(out_dir, f"{name}_{size_name}_{tag}.png")
        resized.save(path)


def main():
    print(f"读取: {SRC}")
    img = Image.open(SRC)
    print(f"原图: {img.size}")

    img = remove_white_bg(img, white_thresh=235)
    img = trim_to_content(img)
    print(f"处理后: {img.size}")

    variants = make_variants(img)

    for size_name, base_px in SIZES.items():
        for tag, scale in SCALE_TAGS.items():
            size_px = int(base_px * scale)
            save_variants(variants, size_px, size_name, tag, FRAMES)

    print(f"[完成] {len(variants)} 变体 x {len(SIZES)} 尺寸 x {len(SCALE_TAGS)} 缩放 = {len(variants)*len(SIZES)*len(SCALE_TAGS)} 张")


if __name__ == "__main__":
    main()
