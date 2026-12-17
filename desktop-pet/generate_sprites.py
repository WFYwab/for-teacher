# -*- coding: utf-8 -*-
"""
Q版桌宠精灵图生成
特征：大头小身、圆滚滚、超大动漫眼、短胖腿、软萌尾巴
"""
import os
import math
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "assets", "frames")

# 各品种配色
BREEDS = {
    "cow":     {"body": (35, 35, 40),    "belly": (245, 245, 245), "paw": (245, 245, 245), "ear": (35, 35, 40),  "eye": (120, 180, 80),  "nose": (255, 150, 150)},
    "black":   {"body": (25, 25, 28),    "belly": (45, 45, 50),    "paw": (245, 245, 245), "ear": (25, 25, 28),  "eye": (120, 180, 80),  "nose": (255, 150, 150)},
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


def draw_q_cat(breed_key, pose, direction, size_px):
    """Q版侧面猫：头占55%，圆滚滚身体，超大眼睛"""
    c = BREEDS[breed_key]
    W = int(size_px * 1.4)
    H = size_px
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    body = c["body"]
    belly = c["belly"]
    paw = c["paw"]
    ear = c["ear"]
    eye_color = c["eye"]
    nose = c["nose"]
    dark = (25, 25, 30)

    cx = W // 2
    bottom = H - 2

    # ===== Q版比例：头大身小 =====
    head_r = int(size_px * 0.28)  # 头很大
    head_cx = cx - int(size_px * 0.08)
    head_cy = int(size_px * 0.32)

    body_r = int(size_px * 0.22)  # 身体是个圆滚滚的球
    body_cx = cx + int(size_px * 0.02)
    body_cy = head_cy + head_r + body_r - int(size_px * 0.08)

    # ===== 尾巴（短而圆，向上翘） =====
    tail_x = body_cx + body_r - 4
    tail_y = body_cy - body_r // 2
    d.ellipse([tail_x - 5, tail_y - 5, tail_x + 5, tail_y + 5], fill=body)
    d.arc([tail_x - 12, tail_y - 25, tail_x + 12, tail_y + 5], start=200, end=340, fill=body, width=max(3, size_px // 20))
    # 尾巴尖
    d.ellipse([tail_x + 6, tail_y - 28, tail_x + 14, tail_y - 18], fill=paw)

    # ===== 腿（短胖，白色爪子） =====
    leg_h = max(5, int(size_px * 0.08))
    leg_w = max(6, int(size_px * 0.1))
    leg_y = body_cy + body_r - 2
    if pose == "walk1":
        d.ellipse([body_cx - body_r // 2, leg_y, body_cx - body_r // 2 + leg_w, leg_y + leg_h], fill=body)
        d.ellipse([body_cx + body_r // 2 - leg_w, leg_y - 3, body_cx + body_r // 2, leg_y + leg_h - 3], fill=body)
        d.ellipse([body_cx - body_r // 2, leg_y + leg_h - 4, body_cx - body_r // 2 + leg_w, leg_y + leg_h], fill=paw)
        d.ellipse([body_cx + body_r // 2 - leg_w, leg_y + leg_h - 7, body_cx + body_r // 2, leg_y + leg_h - 1], fill=paw)
    elif pose == "walk2":
        d.ellipse([body_cx - body_r // 2, leg_y - 3, body_cx - body_r // 2 + leg_w, leg_y + leg_h - 3], fill=body)
        d.ellipse([body_cx + body_r // 2 - leg_w, leg_y, body_cx + body_r // 2, leg_y + leg_h], fill=body)
        d.ellipse([body_cx - body_r // 2, leg_y + leg_h - 7, body_cx - body_r // 2 + leg_w, leg_y + leg_h - 1], fill=paw)
        d.ellipse([body_cx + body_r // 2 - leg_w, leg_y + leg_h - 4, body_cx + body_r // 2, leg_y + leg_h], fill=paw)
    else:
        d.ellipse([body_cx - body_r // 2, leg_y, body_cx - body_r // 2 + leg_w, leg_y + leg_h], fill=body)
        d.ellipse([body_cx + body_r // 2 - leg_w, leg_y, body_cx + body_r // 2, leg_y + leg_h], fill=body)
        d.ellipse([body_cx - body_r // 2, leg_y + leg_h - 4, body_cx - body_r // 2 + leg_w, leg_y + leg_h], fill=paw)
        d.ellipse([body_cx + body_r // 2 - leg_w, leg_y + leg_h - 4, body_cx + body_r // 2, leg_y + leg_h], fill=paw)

    # ===== 圆滚滚身体 =====
    d.ellipse([body_cx - body_r, body_cy - body_r, body_cx + body_r, body_cy + body_r], fill=body)
    # 白肚皮
    d.ellipse([body_cx - body_r // 2, body_cy - body_r // 4, body_cx + body_r // 2, body_cy + body_r - 2], fill=belly)

    # ===== 大头 =====
    d.ellipse([head_cx - head_r, head_cy - head_r, head_cx + head_r, head_cy + head_r], fill=body)
    # 白色口鼻区（更圆更大）
    d.ellipse([head_cx - head_r + 4, head_cy + 4, head_cx + head_r - 6, head_cy + head_r - 2], fill=belly)

    # ===== 三角耳（更尖更Q） =====
    ear_h = int(head_r * 0.7)
    ear_w = int(head_r * 0.4)
    d.polygon([(head_cx - head_r + 3, head_cy - head_r + 5),
               (head_cx - head_r - 4, head_cy - head_r - ear_h + 6),
               (head_cx - head_r + ear_w + 3, head_cy - head_r + 5)], fill=ear)
    d.polygon([(head_cx + head_r - 3, head_cy - head_r + 5),
               (head_cx + head_r + 4, head_cy - head_r - ear_h + 6),
               (head_cx + head_r - ear_w - 3, head_cy - head_r + 5)], fill=ear)

    # ===== 超大圆动漫眼 =====
    eye_r = max(4, int(head_r * 0.4))
    eye_y = head_cy - 2
    eye_dx = int(head_r * 0.5)
    # 眼白
    d.ellipse([head_cx - eye_dx - eye_r, eye_y - eye_r, head_cx - eye_dx + eye_r, eye_y + eye_r], fill=(255, 255, 255))
    d.ellipse([head_cx + eye_dx - eye_r, eye_y - eye_r, head_cx + eye_dx + eye_r, eye_y + eye_r], fill=(255, 255, 255))
    # 虹膜（占满眼白）
    iris_r = max(3, int(eye_r * 0.85))
    d.ellipse([head_cx - eye_dx - iris_r, eye_y - iris_r, head_cx - eye_dx + iris_r, eye_y + iris_r], fill=eye_color)
    d.ellipse([head_cx + eye_dx - iris_r, eye_y - iris_r, head_cx + eye_dx + iris_r, eye_y + iris_r], fill=eye_color)
    # 瞳孔（大黑圆）
    pupil_r = max(2, int(iris_r * 0.65))
    d.ellipse([head_cx - eye_dx - pupil_r, eye_y - pupil_r, head_cx - eye_dx + pupil_r, eye_y + pupil_r], fill=dark)
    d.ellipse([head_cx + eye_dx - pupil_r, eye_y - pupil_r, head_cx + eye_dx + pupil_r, eye_y + pupil_r], fill=dark)
    # 高光（大小两个白点，Q版灵魂）
    hl1_r = max(2, int(pupil_r * 0.4))
    d.ellipse([head_cx - eye_dx - pupil_r // 2 - 1, eye_y - pupil_r - hl1_r + 2, head_cx - eye_dx - pupil_r // 2 + hl1_r + 1, eye_y - pupil_r + hl1_r], fill=(255, 255, 255))
    d.ellipse([head_cx + eye_dx - pupil_r // 2 - 1, eye_y - pupil_r - hl1_r + 2, head_cx + eye_dx - pupil_r // 2 + hl1_r + 1, eye_y - pupil_r + hl1_r], fill=(255, 255, 255))
    hl2_r = max(1, int(hl1_r * 0.5))
    d.ellipse([head_cx - eye_dx + pupil_r // 3, eye_y + pupil_r // 3, head_cx - eye_dx + pupil_r // 3 + hl2_r * 2, eye_y + pupil_r // 3 + hl2_r], fill=(255, 255, 255))
    d.ellipse([head_cx + eye_dx + pupil_r // 3, eye_y + pupil_r // 3, head_cx + eye_dx + pupil_r // 3 + hl2_r * 2, eye_y + pupil_r // 3 + hl2_r], fill=(255, 255, 255))

    # ===== 小鼻子 =====
    d.ellipse([head_cx - 2, head_cy + 6, head_cx + 2, head_cy + 9], fill=nose)

    # 朝左翻转
    if direction == "left":
        img = img.transpose(Image.FLIP_LEFT_RIGHT)

    return img


def draw_q_typing(breed_key, paw_state, size_px):
    """Q版正面蹲坐：大头小身，白色前爪"""
    c = BREEDS[breed_key]
    body = c["body"]
    belly = c["belly"]
    paw = c["paw"]
    ear = c["ear"]
    eye_color = c["eye"]
    nose = c["nose"]
    dark = (25, 25, 30)

    W = int(size_px * 1.4)
    H = size_px
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    cx = W // 2

    # ===== Q版大头 =====
    head_r = int(size_px * 0.3)
    head_cy = int(size_px * 0.3)

    # ===== 圆身体 =====
    body_r = int(size_px * 0.24)
    body_cy = head_cy + head_r + body_r - int(size_px * 0.1)

    # 圆身体
    d.ellipse([cx - body_r, body_cy - body_r, cx + body_r, body_cy + body_r], fill=body)
    d.ellipse([cx - body_r // 2, body_cy - body_r // 4, cx + body_r // 2, body_cy + body_r - 2], fill=belly)

    # 大头
    d.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r], fill=body)
    d.ellipse([cx - head_r + 4, head_cy + 4, cx + head_r - 4, head_cy + head_r - 2], fill=belly)

    # 三角耳
    ear_h = int(head_r * 0.7)
    ear_w = int(head_r * 0.4)
    d.polygon([(cx - head_r + 3, head_cy - head_r + 5),
               (cx - head_r - 4, head_cy - head_r - ear_h + 6),
               (cx - head_r + ear_w + 3, head_cy - head_r + 5)], fill=ear)
    d.polygon([(cx + head_r - 3, head_cy - head_r + 5),
               (cx + head_r + 4, head_cy - head_r - ear_h + 6),
               (cx + head_r - ear_w - 3, head_cy - head_r + 5)], fill=ear)

    # 超大圆眼
    eye_r = max(4, int(head_r * 0.4))
    eye_y = head_cy - 2
    eye_dx = int(head_r * 0.5)
    d.ellipse([cx - eye_dx - eye_r, eye_y - eye_r, cx - eye_dx + eye_r, eye_y + eye_r], fill=(255, 255, 255))
    d.ellipse([cx + eye_dx - eye_r, eye_y - eye_r, cx + eye_dx + eye_r, eye_y + eye_r], fill=(255, 255, 255))
    iris_r = max(3, int(eye_r * 0.85))
    d.ellipse([cx - eye_dx - iris_r, eye_y - iris_r, cx - eye_dx + iris_r, eye_y + iris_r], fill=eye_color)
    d.ellipse([cx + eye_dx - iris_r, eye_y - iris_r, cx + eye_dx + iris_r, eye_y + iris_r], fill=eye_color)
    pupil_r = max(2, int(iris_r * 0.65))
    d.ellipse([cx - eye_dx - pupil_r, eye_y - pupil_r, cx - eye_dx + pupil_r, eye_y + pupil_r], fill=dark)
    d.ellipse([cx + eye_dx - pupil_r, eye_y - pupil_r, cx + eye_dx + pupil_r, eye_y + pupil_r], fill=dark)
    hl1_r = max(2, int(pupil_r * 0.4))
    d.ellipse([cx - eye_dx - pupil_r // 2 - 1, eye_y - pupil_r - hl1_r + 2, cx - eye_dx - pupil_r // 2 + hl1_r + 1, eye_y - pupil_r + hl1_r], fill=(255, 255, 255))
    d.ellipse([cx + eye_dx - pupil_r // 2 - 1, eye_y - pupil_r - hl1_r + 2, cx + eye_dx - pupil_r // 2 + hl1_r + 1, eye_y - pupil_r + hl1_r], fill=(255, 255, 255))
    hl2_r = max(1, int(hl1_r * 0.5))
    d.ellipse([cx - eye_dx + pupil_r // 3, eye_y + pupil_r // 3, cx - eye_dx + pupil_r // 3 + hl2_r * 2, eye_y + pupil_r // 3 + hl2_r], fill=(255, 255, 255))
    d.ellipse([cx + eye_dx + pupil_r // 3, eye_y + pupil_r // 3, cx + eye_dx + pupil_r // 3 + hl2_r * 2, eye_y + pupil_r // 3 + hl2_r], fill=(255, 255, 255))

    # 小鼻子
    d.ellipse([cx - 2, head_cy + 6, cx + 2, head_cy + 9], fill=nose)

    # 白色前爪
    paw_y = body_cy + body_r - 4
    paw_dx = body_r // 2
    paw_r = max(5, size_px // 16)
    lift = max(10, size_px // 9) if paw_state in (1, 3) else 0
    lift_r = max(10, size_px // 9) if paw_state in (2, 3) else 0
    d.ellipse([cx - paw_dx - paw_r, paw_y - lift - paw_r, cx - paw_dx + paw_r, paw_y - lift + paw_r], fill=paw)
    d.ellipse([cx + paw_dx - paw_r, paw_y - lift_r - paw_r, cx + paw_dx + paw_r, paw_y - lift_r + paw_r], fill=paw)

    return img


def main():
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
                        img = draw_q_cat(breed_key, pose, direction, size_px)
                        path = os.path.join(out_dir, f"cat_{pose}_{direction}_{size_name}_{tag}.png")
                        img.save(path)
                        count += 1
                for i in range(4):
                    img = draw_q_typing(breed_key, i, size_px)
                    path = os.path.join(out_dir, f"type_{i}_{size_name}_{tag}.png")
                    img.save(path)
                    count += 1
        print(f"[Q版] {breed_key}: {count} 张图")


if __name__ == "__main__":
    main()
