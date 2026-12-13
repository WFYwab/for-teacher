# -*- coding: utf-8 -*-
"""
按录屏视频里的动漫风格重绘桌宠精灵图。
特点：大圆动漫眼、白爪、长卷尾巴、尖三角耳、圆润身体。
"""
import os
import math
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "assets", "frames")

# 各品种配色（参考视频）
BREEDS = {
    "cow":     {"body": (35, 35, 40),    "belly": (245, 245, 245), "paw": (245, 245, 245), "ear": (35, 35, 40),  "eye": (120, 180, 80),  "nose": (255, 150, 150)},
    "black":   {"body": (25, 25, 28),    "belly": (35, 35, 38),    "paw": (245, 245, 245), "ear": (25, 25, 28),  "eye": (120, 180, 80),  "nose": (255, 150, 150)},
    "siamese": {"body": (235, 230, 220), "belly": (240, 235, 225), "paw": (60, 50, 45),   "ear": (60, 50, 45),  "eye": (100, 180, 230), "nose": (255, 150, 150)},
    "orange":  {"body": (245, 165, 50),  "belly": (255, 200, 120), "paw": (255, 220, 160),"ear": (220, 140, 40),"eye": (120, 180, 80),  "nose": (255, 150, 150)},
    "dog":     {"body": (180, 140, 90),  "belly": (220, 190, 150), "paw": (230, 200, 160),"ear": (140, 100, 60),"eye": (100, 80, 50),    "nose": (100, 80, 60)},
    "ragdoll": {"body": (240, 238, 232), "belly": (245, 243, 238), "paw": (255, 255, 255),"ear": (150, 130, 120),"eye": (120, 190, 240), "nose": (255, 180, 180)},
    "bengal":  {"body": (200, 160, 100), "belly": (230, 200, 150), "paw": (240, 210, 170),"ear": (80, 60, 40),  "eye": (140, 190, 80),  "nose": (255, 150, 150)},
    "tabby":   {"body": (150, 140, 130), "belly": (200, 195, 185), "paw": (220, 215, 205),"ear": (100, 90, 80), "eye": (140, 190, 80),  "nose": (255, 150, 150)},
}

SIZE_PX = {"small": 64, "medium": 90, "large": 128}
SCALE_TAGS = {"s100": 1.0, "s125": 1.25, "s150": 1.5, "s175": 1.75, "s200": 2.0, "s250": 2.5, "s300": 3.0}
POSES = ["idle", "walk1", "walk2", "sit"]


def draw_anime_cat(breed_key, pose, direction, size_px):
    """画一只动漫风格的猫（侧面），模仿视频里的造型"""
    c = BREEDS[breed_key]
    W = int(size_px * 1.3)
    H = size_px
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    body = c["body"]
    belly = c["belly"]
    paw = c["paw"]
    ear = c["ear"]
    eye = c["eye"]
    nose = c["nose"]
    dark = (20, 20, 20)

    cx = W // 2

    # ===== 尾巴（长，向上卷曲） =====
    tail_base_x = cx + int(size_px * 0.25)
    tail_base_y = H - int(size_px * 0.35)
    tail_tip_y = tail_base_y - int(size_px * 0.35)
    d.ellipse([tail_base_x - 4, tail_base_y - 4, tail_base_x + 4, tail_base_y + 4], fill=body)
    d.line([(tail_base_x, tail_base_y), (tail_base_x + 8, tail_base_y - 10),
            (tail_base_x + 6, tail_tip_y), (tail_base_x - 2, tail_tip_y - 4)], fill=body, width=max(3, size_px // 25))
    # 尾巴尖白色
    d.ellipse([tail_base_x - 6, tail_tip_y - 8, tail_base_x + 2, tail_tip_y], fill=paw)

    # ===== 身体（圆润椭圆） =====
    body_w = int(size_px * 0.42)
    body_h = int(size_px * 0.38)
    body_cy = H - int(size_px * 0.15)
    body_top = body_cy - body_h // 2
    body_bottom = body_cy + body_h // 2
    d.ellipse([cx - body_w // 2, body_top, cx + body_w // 2, body_bottom], fill=body)

    # 白肚皮
    d.ellipse([cx - body_w // 4, body_top + body_h // 4, cx + body_w // 4, body_bottom], fill=belly)

    # ===== 腿（白色爪子） =====
    leg_y = body_bottom - 2
    if pose == "walk1":
        d.ellipse([cx - 16, leg_y, cx - 8, leg_y + 10], fill=body)
        d.ellipse([cx + 4, leg_y - 5, cx + 12, leg_y + 5], fill=body)
        d.ellipse([cx - 16, leg_y + 4, cx - 8, leg_y + 10], fill=paw)
        d.ellipse([cx + 4, leg_y - 1, cx + 12, leg_y + 5], fill=paw)
    elif pose == "walk2":
        d.ellipse([cx - 16, leg_y - 5, cx - 8, leg_y + 5], fill=body)
        d.ellipse([cx + 4, leg_y, cx + 12, leg_y + 10], fill=body)
        d.ellipse([cx - 16, leg_y - 1, cx - 8, leg_y + 5], fill=paw)
        d.ellipse([cx + 4, leg_y + 4, cx + 12, leg_y + 10], fill=paw)
    else:
        d.ellipse([cx - 16, leg_y, cx - 7, leg_y + 10], fill=body)
        d.ellipse([cx + 7, leg_y, cx + 16, leg_y + 10], fill=body)
        d.ellipse([cx - 16, leg_y + 4, cx - 7, leg_y + 10], fill=paw)
        d.ellipse([cx + 7, leg_y + 4, cx + 16, leg_y + 10], fill=paw)

    # ===== 头 =====
    head_r = int(size_px * 0.2)
    head_cx = cx - int(size_px * 0.15)
    head_cy = body_top - head_r // 3
    d.ellipse([head_cx - head_r, head_cy - head_r, head_cx + head_r, head_cy + head_r], fill=body)

    # 白色口鼻区
    d.ellipse([head_cx - head_r + 2, head_cy + 2, head_cx + head_r - 4, head_cy + head_r - 2], fill=belly)

    # ===== 尖三角耳 =====
    ear_h = int(head_r * 0.9)
    ear_w = int(head_r * 0.5)
    d.polygon([(head_cx - head_r + 2, head_cy - head_r + 2),
               (head_cx - head_r - 3, head_cy - head_r - ear_h + 4),
               (head_cx - head_r + ear_w + 2, head_cy - head_r + 2)], fill=ear)
    d.polygon([(head_cx + head_r - 2, head_cy - head_r + 2),
               (head_cx + head_r + 3, head_cy - head_r - ear_h + 4),
               (head_cx + head_r - ear_w - 2, head_cy - head_r + 2)], fill=ear)

    # ===== 大圆动漫眼 =====
    eye_r = max(3, int(head_r * 0.32))
    eye_y = head_cy - 2
    eye_dx = int(head_r * 0.45)
    # 眼白
    d.ellipse([head_cx - eye_dx - eye_r, eye_y - eye_r, head_cx - eye_dx + eye_r, eye_y + eye_r], fill=(255, 255, 255))
    d.ellipse([head_cx + eye_dx - eye_r, eye_y - eye_r, head_cx + eye_dx + eye_r, eye_y + eye_r], fill=(255, 255, 255))
    # 虹膜
    iris_r = max(2, int(eye_r * 0.7))
    d.ellipse([head_cx - eye_dx - iris_r, eye_y - iris_r, head_cx - eye_dx + iris_r, eye_y + iris_r], fill=eye)
    d.ellipse([head_cx + eye_dx - iris_r, eye_y - iris_r, head_cx + eye_dx + iris_r, eye_y + iris_r], fill=eye)
    # 瞳孔
    pupil_r = max(1, int(iris_r * 0.55))
    d.ellipse([head_cx - eye_dx - pupil_r, eye_y - pupil_r, head_cx - eye_dx + pupil_r, eye_y + pupil_r], fill=dark)
    d.ellipse([head_cx + eye_dx - pupil_r, eye_y - pupil_r, head_cx + eye_dx + pupil_r, eye_y + pupil_r], fill=dark)
    # 高光
    hl_r = max(1, int(pupil_r * 0.35))
    d.ellipse([head_cx - eye_dx - pupil_r // 2, eye_y - pupil_r - hl_r, head_cx - eye_dx - pupil_r // 2 + hl_r * 2, eye_y - pupil_r + hl_r], fill=(255, 255, 255))
    d.ellipse([head_cx + eye_dx - pupil_r // 2, eye_y - pupil_r - hl_r, head_cx + eye_dx - pupil_r // 2 + hl_r * 2, eye_y - pupil_r + hl_r], fill=(255, 255, 255))

    # ===== 小鼻子 =====
    d.ellipse([head_cx - 2, head_cy + 5, head_cx + 2, head_cy + 8], fill=nose)

    # 朝左翻转
    if direction == "left":
        img = img.transpose(Image.FLIP_LEFT_RIGHT)

    return img


def draw_typing_cat(breed_key, paw_state, size_px):
    """正面蹲在键盘后面，模仿视频里的正面造型"""
    c = BREEDS[breed_key]
    body = c["body"]
    belly = c["belly"]
    paw = c["paw"]
    ear = c["ear"]
    eye = c["eye"]
    nose = c["nose"]
    dark = (20, 20, 20)

    W = int(size_px * 1.3)
    H = size_px
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    cx = W // 2

    # ===== 身体 =====
    body_w = int(size_px * 0.45)
    body_h = int(size_px * 0.42)
    body_cy = H - int(size_px * 0.12)
    body_top = body_cy - body_h // 2
    body_bottom = body_cy + body_h // 2
    d.ellipse([cx - body_w // 2, body_top, cx + body_w // 2, body_bottom], fill=body)
    d.ellipse([cx - body_w // 4, body_top + body_h // 4, cx + body_w // 4, body_bottom], fill=belly)

    # ===== 头 =====
    head_r = int(size_px * 0.2)
    head_cy = body_top - head_r // 3
    d.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r], fill=body)

    # 白色口鼻区
    d.ellipse([cx - head_r + 2, head_cy + 2, cx + head_r - 2, head_cy + head_r - 2], fill=belly)

    # ===== 尖三角耳（正面两只） =====
    ear_h = int(head_r * 0.9)
    ear_w = int(head_r * 0.45)
    d.polygon([(cx - head_r + 2, head_cy - head_r + 2),
               (cx - head_r - 3, head_cy - head_r - ear_h + 4),
               (cx - head_r + ear_w + 2, head_cy - head_r + 2)], fill=ear)
    d.polygon([(cx + head_r - 2, head_cy - head_r + 2),
               (cx + head_r + 3, head_cy - head_r - ear_h + 4),
               (cx + head_r - ear_w - 2, head_cy - head_r + 2)], fill=ear)

    # ===== 大圆动漫眼 =====
    eye_r = max(3, int(head_r * 0.32))
    eye_y = head_cy - 2
    eye_dx = int(head_r * 0.45)
    d.ellipse([cx - eye_dx - eye_r, eye_y - eye_r, cx - eye_dx + eye_r, eye_y + eye_r], fill=(255, 255, 255))
    d.ellipse([cx + eye_dx - eye_r, eye_y - eye_r, cx + eye_dx + eye_r, eye_y + eye_r], fill=(255, 255, 255))
    iris_r = max(2, int(eye_r * 0.7))
    d.ellipse([cx - eye_dx - iris_r, eye_y - iris_r, cx - eye_dx + iris_r, eye_y + iris_r], fill=eye)
    d.ellipse([cx + eye_dx - iris_r, eye_y - iris_r, cx + eye_dx + iris_r, eye_y + iris_r], fill=eye)
    pupil_r = max(1, int(iris_r * 0.55))
    d.ellipse([cx - eye_dx - pupil_r, eye_y - pupil_r, cx - eye_dx + pupil_r, eye_y + pupil_r], fill=dark)
    d.ellipse([cx + eye_dx - pupil_r, eye_y - pupil_r, cx + eye_dx + pupil_r, eye_y + pupil_r], fill=dark)
    hl_r = max(1, int(pupil_r * 0.35))
    d.ellipse([cx - eye_dx - pupil_r // 2, eye_y - pupil_r - hl_r, cx - eye_dx - pupil_r // 2 + hl_r * 2, eye_y - pupil_r + hl_r], fill=(255, 255, 255))
    d.ellipse([cx + eye_dx - pupil_r // 2, eye_y - pupil_r - hl_r, cx + eye_dx - pupil_r // 2 + hl_r * 2, eye_y - pupil_r + hl_r], fill=(255, 255, 255))

    # ===== 鼻子 =====
    d.ellipse([cx - 2, head_cy + 5, cx + 2, head_cy + 8], fill=nose)

    # ===== 前爪（白色，根据 paw_state 抬起） =====
    paw_y = body_bottom - 4
    paw_dx = body_w // 3
    paw_r = max(4, size_px // 18)
    lift = max(8, size_px // 10) if paw_state in (1, 3) else 0
    lift_r = max(8, size_px // 10) if paw_state in (2, 3) else 0
    # 左爪
    d.ellipse([cx - paw_dx - paw_r, paw_y - lift - paw_r, cx - paw_dx + paw_r, paw_y - lift + paw_r], fill=paw)
    # 右爪
    d.ellipse([cx + paw_dx - paw_r, paw_y - lift_r - paw_r, cx + paw_dx + paw_r, paw_y - lift_r + paw_r], fill=paw)

    return img


def main():
    # 清空旧帧
    import shutil
    if os.path.exists(FRAMES):
        shutil.rmtree(FRAMES)
    os.makedirs(FRAMES, exist_ok=True)

    for breed_key in BREEDS:
        out_dir = os.path.join(FRAMES, breed_key)
        os.makedirs(out_dir, exist_ok=True)
        count = 0
        for size_name, size_px_base in SIZE_PX.items():
            for tag, scale in SCALE_TAGS.items():
                size_px = int(size_px_base * scale)
                for pose in POSES:
                    for direction in ("right", "left"):
                        img = draw_anime_cat(breed_key, pose, direction, size_px)
                        path = os.path.join(out_dir, f"cat_{pose}_{direction}_{size_name}_{tag}.png")
                        img.save(path)
                        count += 1
                for i in range(4):
                    img = draw_typing_cat(breed_key, i, size_px)
                    path = os.path.join(out_dir, f"type_{i}_{size_name}_{tag}.png")
                    img.save(path)
                    count += 1
        print(f"[OK] {breed_key}: {count} 张图")


if __name__ == "__main__":
    main()
