"""生成工地示例照片（PIL 绘制）供离线演示使用。

输出到 frontend/public/demo/ 目录，前端可直接引用。
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent.parent / "frontend" / "public" / "demo"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 540, 380
FONT_TINY = 18


def _font(size=18):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", size)
    except Exception:
        try:
            return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
        except Exception:
            return ImageFont.load_default()


def draw_scene(scene: str):
    img = Image.new("RGB", (W, H), "#f0f4f8")
    d = ImageDraw.Draw(img)
    f = _font(FONT_TINY)
    f12 = _font(12)

    if scene == "no_harness":
        # 天空
        d.rectangle([0, 0, W, int(H * 0.35)], fill="#87ceeb")
        # 地面
        d.rectangle([0, int(H * 0.85), W, H], fill="#6b8e23")
        # 建筑轮廓
        d.rectangle([80, 60, W - 80, int(H * 0.85)], fill="#9ca3af", outline="#4b5563", width=3)
        # 脚手架横杆
        for y in range(100, int(H * 0.8), 50):
            d.line([70, y, W - 70, y], fill="#d97706", width=3)
        # 脚手架竖杆
        for x in range(110, W - 90, 80):
            d.line([x, 80, x, int(H * 0.85)], fill="#d97706", width=3)
        # 作业平台
        d.rectangle([140, 200, 300, 220], fill="#fcd34d", outline="#b45309", width=2)
        # 工人（未系安全绳）
        head = (210, 160)
        body = (210, 185)
        d.ellipse([head[0] - 10, head[1] - 10, head[0] + 10, head[1] + 10], fill="#fbbf24", outline="#000")
        d.line([head[0], head[1] + 10, body[0], body[1]], fill="#000", width=3)
        d.line([body[0], body[1], body[0] - 15, body[1] + 20], fill="#000", width=3)
        d.line([body[0], body[1], body[0] + 15, body[1] + 20], fill="#000", width=3)
        # 安全绳本应在此但未系
        d.rectangle([140, 220, 300, 225], fill="#ef4444")
        d.text((150, 230), "⚠ 未系安全绳", fill="#dc2626", font=f)
        # 红色×
        d.line([900, 100, 150, 150], fill="#dc2626", width=5)
        d.line([150, 100, 900, 150], fill="#dc2626", width=5)
        # 标注
        d.text((10, 10), "示例场景：高处作业未系安全带", fill="#1e3a5f", font=f)
        d.text((10, 36), "（示意图片，用于离线演示巡检闭环）", fill="#64748b", font=f12)

    elif scene == "edge_guard":
        # 天空
        d.rectangle([0, 0, W, int(H * 0.5)], fill="#bae6fd")
        # 楼面
        d.rectangle([0, int(H * 0.5), W, int(H * 0.78)], fill="#cbd5e1", outline="#64748b", width=2)
        # 楼面边缘线
        d.line([0, int(H * 0.5), W, int(H * 0.5)], fill="#dc2626", width=6)
        # 边缘缺口
        d.rectangle([W // 2 - 60, int(H * 0.5) - 5, W // 2 + 60, int(H * 0.5) + 5], fill="#f0f4f8")
        # 地面
        d.rectangle([0, int(H * 0.78), W, H], fill="#6b8e23")
        # 材料堆在通道
        d.rectangle([340, int(H * 0.55), 400, int(H * 0.75)], fill="#f59e0b", outline="#92400e", width=2)
        d.text((345, int(H * 0.76)), "材料堵塞", fill="#92400e", font=f12)
        # 标注
        d.text((10, 10), "示例场景：临边防护缺失 + 通道堵塞", fill="#1e3a5f", font=f)
        d.text((10, 36), "（示意图片，用于离线演示巡检闭环）", fill="#64748b", font=f12)
        # 红色× 在缺口处
        cx, cy = W // 2, int(H * 0.5) - 20
        d.line([cx - 20, cy - 20, cx + 20, cy + 20], fill="#dc2626", width=5)
        d.line([cx + 20, cy - 20, cx - 20, cy + 20], fill="#dc2626", width=5)

    else:  # clean
        # 天空
        d.rectangle([0, 0, W, int(H * 0.4)], fill="#bae6fd")
        # 建筑
        d.rectangle([100, 40, W - 100, int(H * 0.8)], fill="#94a3b8", outline="#475569", width=3)
        # 安全网
        d.rectangle([100, 40, W - 100, int(H * 0.8)], outline="#22c55e", width=2)
        d.text((W // 2 - 40, 80), "安全网", fill="#16a34a", font=f)
        # 地面
        d.rectangle([0, int(H * 0.8), W, H], fill="#6b8e23")
        # 工人正确佩戴安全帽
        cx, cy = W // 2, int(H * 0.7)
        d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill="#f59e0b", outline="#000")
        d.line([cx, cy + 10, cx, cy + 30], fill="#000", width=3)
        d.line([cx, cy + 30, cx - 18, cy + 50], fill="#000", width=3)
        d.line([cx, cy + 30, cx + 18, cy + 50], fill="#000", width=3)
        # 安全帽
        d.arc([cx - 14, cy - 14, cx + 14, cy + 4], 0, 360, fill="#f97316", width=4)
        # 标注
        d.text((10, 10), "示例场景：规范施工（无风险）", fill="#1e3a5f", font=f)
        d.text((10, 36), "（示意图片，用于离线演示巡检闭环）", fill="#64748b", font=f12)
        d.text((W // 2 - 60, int(H * 0.9)), "✓ 安全防护到位", fill="#16a34a", font=f)

    path = OUT / f"demo_{scene}.png"
    img.save(path)
    print(f"  OK {path.name}  ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    print("生成示例工地照片…")
    draw_scene("no_harness")
    draw_scene("edge_guard")
    draw_scene("clean")
    print(f"全部生成至 {OUT}")