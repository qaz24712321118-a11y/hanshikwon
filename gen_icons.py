#!/usr/bin/env python3
"""
gen_icons.py
------------
為「韓食苑 Hanshikwon」PWA 產生所有需要的 App Icon 圖檔。

用法：
    python3 gen_icons.py

會在 ./icons 資料夾中產生：
    - icon-{size}x{size}.png          一般 icon (16 ~ 512)
    - icon-maskable-{size}x{size}.png Android 自適應圖示 (192 / 512)
    - apple-touch-icon.png            iOS 主畫面圖示 (180x180)
    - favicon-16x16.png / favicon-32x32.png
    - favicon.ico                     多尺寸 ico

需要套件：Pillow (pip install Pillow --break-system-packages)
"""

import os
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# 品牌設定（與 index.html 中 tailwind.config 的 brand 色票一致）
# ---------------------------------------------------------------------------
BRAND_600 = (220, 38, 38, 255)     # #dc2626  主色
BRAND_800 = (153, 27, 27, 255)     # #991b1b  漸層深色
WHITE = (255, 255, 255, 255)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")

# 一般圖示尺寸（給 manifest.json 的 icons 陣列使用）
ICON_SIZES = [16, 32, 72, 96, 128, 144, 152, 167, 180, 192, 384, 512]
# Android maskable（自適應）圖示尺寸
MASKABLE_SIZES = [192, 512]

# 嘗試尋找可用的中文粗體字型
FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
]


def find_font():
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return path
    return None


FONT_PATH = find_font()


def get_font(size):
    if FONT_PATH:
        try:
            return ImageFont.truetype(FONT_PATH, size, index=0)
        except Exception:
            pass
    return ImageFont.load_default()


def radial_background(size, inset=0):
    """畫一個帶有輕微對角漸層的圓角方形背景（品牌紅）。"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    corner_radius = int(size * 0.22)
    rect = [inset, inset, size - inset, size - inset]

    # 用簡單的上下漸層模擬 brand-600 -> brand-800
    gradient = Image.new("RGBA", (1, size), (0, 0, 0, 0))
    for y in range(size):
        t = y / max(size - 1, 1)
        r = int(BRAND_600[0] + (BRAND_800[0] - BRAND_600[0]) * t)
        g = int(BRAND_600[1] + (BRAND_800[1] - BRAND_600[1]) * t)
        b = int(BRAND_600[2] + (BRAND_800[2] - BRAND_600[2]) * t)
        gradient.putpixel((0, y), (r, g, b, 255))
    gradient = gradient.resize((size, size))

    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(rect, radius=corner_radius, fill=255)

    img.paste(gradient, (0, 0), mask)
    return img


def draw_logo(size, maskable=False):
    """
    繪製圖示本體：品牌漸層背景 + 白色「韓」字 + 底部細節線。
    maskable=True 時會保留較大安全邊界（外圍 20%），避免在 Android 上被裁切。
    """
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    if maskable:
        # Maskable icon 規範：整張圖需滿版塗色（無透明背景），
        # 主要圖像需落在中央安全區（直徑約為畫布的 80%）內。
        bg = Image.new("RGBA", (size, size), BRAND_600)
        grad = Image.new("RGBA", (1, size), (0, 0, 0, 0))
        for y in range(size):
            t = y / max(size - 1, 1)
            r = int(BRAND_600[0] + (BRAND_800[0] - BRAND_600[0]) * t)
            g = int(BRAND_600[1] + (BRAND_800[1] - BRAND_600[1]) * t)
            b = int(BRAND_600[2] + (BRAND_800[2] - BRAND_600[2]) * t)
            grad.putpixel((0, y), (r, g, b, 255))
        bg = grad.resize((size, size))
        canvas.paste(bg, (0, 0))
        content_scale = 0.62  # 安全區內字體比例
    else:
        bg = radial_background(size, inset=0)
        canvas.paste(bg, (0, 0), bg)
        content_scale = 0.56

    draw = ImageDraw.Draw(canvas)

    # 中央白色圓形徽章（呼應網站 logo 的圓形鍋具圖示）
    badge_ratio = 0.74 if not maskable else 0.8
    badge_size = int(size * badge_ratio)
    badge_offset = (size - badge_size) // 2

    # 白色「韓」字
    font_size = int(size * content_scale)
    font = get_font(font_size)
    text = "韓"

    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    text_x = (size - text_w) / 2 - bbox[0]
    text_y = (size - text_h) / 2 - bbox[1]

    # 輕微陰影，提升在淺色底上的可辨識度
    shadow_offset = max(1, size // 128)
    draw.text((text_x + shadow_offset, text_y + shadow_offset), text,
               font=font, fill=(0, 0, 0, 60))
    draw.text((text_x, text_y), text, font=font, fill=WHITE)

    return canvas


def save_png(img, path):
    img.save(path, "PNG")
    print(f"  已產生: {os.path.relpath(path)}  ({img.width}x{img.height})")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("開始產生韓食苑 PWA Icons ...")
    if not FONT_PATH:
        print("  警告：找不到中文字型，將以系統預設字型繪製（可能無法顯示中文字）。")

    # 1) 標準圖示
    for size in ICON_SIZES:
        icon = draw_logo(size, maskable=False)
        save_png(icon, os.path.join(OUTPUT_DIR, f"icon-{size}x{size}.png"))

    # 2) Maskable 圖示（Android 自適應圖示）
    for size in MASKABLE_SIZES:
        icon = draw_logo(size, maskable=True)
        save_png(icon, os.path.join(OUTPUT_DIR, f"icon-maskable-{size}x{size}.png"))

    # 3) Apple touch icon（不透明背景，180x180）
    apple_icon = draw_logo(180, maskable=True)
    save_png(apple_icon, os.path.join(OUTPUT_DIR, "apple-touch-icon.png"))

    # 4) Favicon 系列
    favicon_16 = draw_logo(16, maskable=False)
    favicon_32 = draw_logo(32, maskable=False)
    save_png(favicon_16, os.path.join(OUTPUT_DIR, "favicon-16x16.png"))
    save_png(favicon_32, os.path.join(OUTPUT_DIR, "favicon-32x32.png"))

    # 5) favicon.ico（包含多種尺寸）
    ico_path = os.path.join(OUTPUT_DIR, "favicon.ico")
    favicon_src = draw_logo(256, maskable=False)
    favicon_src.save(
        ico_path,
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    )
    print(f"  已產生: {os.path.relpath(ico_path)}")

    print(f"\n完成！共產生 {len(ICON_SIZES) + len(MASKABLE_SIZES) + 4} 個檔案於 '{OUTPUT_DIR}/' 資料夾。")


if __name__ == "__main__":
    main()
