"""只在调整 SVG 后使用。安装包构建使用已提交的图标。"""

from io import BytesIO
from pathlib import Path

import cairosvg
from PIL import Image, ImageFilter


desktop = Path(__file__).resolve().parents[1]
icons = desktop / "icons"
source = desktop.parent / "assets" / "keil2cmake.svg"
png = cairosvg.svg2png(bytestring=source.read_bytes(), output_width=2048, output_height=2048)
image = Image.open(BytesIO(png)).convert("RGBA")
image.resize((1024, 1024), Image.Resampling.LANCZOS).save(icons / "icon.png", optimize=True)
sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
image.save(icons / "icon.ico", sizes=[(size, size) for size in sizes])

# macOS 图形本体占 824 像素，留出与 Dock 图标相同的透明边距。
mac = Image.new("RGBA", (1024, 1024))
tile = image.resize((824, 824), Image.Resampling.LANCZOS)
mask = tile.getchannel("A").point(lambda alpha: round(alpha * .22))
mac.paste((8, 21, 52, 255), (100, 116, 924, 940), mask)
mac = mac.filter(ImageFilter.GaussianBlur(18))
mac.alpha_composite(tile, (100, 100))
mac.save(icons / "icon.icns")
