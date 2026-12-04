import base64
import io
import os
from PIL import Image, ImageDraw, ImageOps

PHOTO_DIR = "assets/photos"
OUTPUT_SVG = "assets/hologram-header.svg"
WIDTH, HEIGHT = 800, 250
SUPPORTED_EXT = (".jpg", ".jpeg", ".png", ".webp")


def make_placeholder(index):
    img = Image.new("RGB", (WIDTH, HEIGHT), (22, 24, 38))
    draw = ImageDraw.Draw(img)
    for x in range(0, WIDTH, 40):
        draw.line([(x, 0), (x, HEIGHT)], fill=(35, 42, 66), width=1)
    for y in range(0, HEIGHT, 40):
        draw.line([(0, y), (WIDTH, y)], fill=(35, 42, 66), width=1)
    accent = [(122, 162, 247), (125, 207, 255), (187, 154, 247), (158, 206, 106), (247, 118, 142)][index % 5]
    draw.rectangle([24, 24, WIDTH - 24, HEIGHT - 24], outline=accent, width=2)
    return img


def encode_image(img):
    rgba = img.convert("RGBA")
    bg = Image.new("RGBA", rgba.size, (26, 27, 38, 255))
    composited = Image.alpha_composite(bg, rgba).convert("RGB")
    fitted = ImageOps.fit(composited, (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    fitted.save(buf, format="JPEG", quality=68, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def load_five_frames():
    files = []
    if os.path.isdir(PHOTO_DIR):
        files = sorted(
            os.path.join(PHOTO_DIR, f)
            for f in os.listdir(PHOTO_DIR)
            if f.lower().endswith(SUPPORTED_EXT)
        )[:5]

    frames = []
    for path in files:
        with Image.open(path) as im:
            frames.append(encode_image(im))

    while len(frames) < 5:
        frames.append(encode_image(make_placeholder(len(frames))))

    return frames


def build_hologram_svg(frames):
    n = len(frames)
    dur = 20.0
    css = []
    defs_images = []
    slides_svg = []

    for i, b64 in enumerate(frames):
        s = i * (100.0 / n)
        e = (i + 1) * (100.0 / n)
        p_in1 = s + 0.8
        p_in2 = s + 1.8
        p_mid = s + 10.0
        p_out1 = e - 1.6
        p_out2 = e - 0.6

        if i == 0:
            css.append(f"""
@keyframes slide_{i} {{
  0% {{ opacity: 1; transform: translateX(-8px) skewX(6deg); }}
  {p_in1:.2f}% {{ opacity: 0.7; transform: translateX(6px) skewX(-4deg); }}
  {p_in2:.2f}% {{ opacity: 1; transform: translateX(0) skewX(0); }}
  {p_mid - 0.3:.2f}% {{ opacity: 1; }}
  {p_mid:.2f}% {{ opacity: 0.86; }}
  {p_mid + 0.3:.2f}% {{ opacity: 1; }}
  {p_out1:.2f}% {{ opacity: 1; transform: translateX(0); }}
  {p_out2:.2f}% {{ opacity: 0.6; transform: translateX(10px) skewX(-8deg); }}
  {e:.2f}%, 99.4% {{ opacity: 0; transform: translateX(0); }}
  100% {{ opacity: 1; transform: translateX(-8px) skewX(6deg); }}
}}""")
        else:
            css.append(f"""
@keyframes slide_{i} {{
  0%, {max(0.0, s - 0.4):.2f}% {{ opacity: 0; transform: translateX(0); }}
  {s:.2f}% {{ opacity: 1; transform: translateX(-10px) skewX(7deg); }}
  {p_in1:.2f}% {{ opacity: 0.72; transform: translateX(7px) skewX(-5deg); }}
  {p_in2:.2f}% {{ opacity: 1; transform: translateX(0) skewX(0); }}
  {p_mid - 0.3:.2f}% {{ opacity: 1; }}
  {p_mid:.2f}% {{ opacity: 0.86; }}
  {p_mid + 0.3:.2f}% {{ opacity: 1; }}
  {p_out1:.2f}% {{ opacity: 1; transform: translateX(0); }}
  {p_out2:.2f}% {{ opacity: 0.6; transform: translateX(10px) skewX(-7deg); }}
  {e:.2f}%, 100% {{ opacity: 0; transform: translateX(0); }}
}}""")

        css.append(f"""
@keyframes glitchA_{i} {{
  0%, {max(0.0, s - 0.3):.2f}% {{ opacity: 0; transform: translate(0, 0); }}
  {s:.2f}% {{ opacity: 0.85; transform: translate(-14px, -2px); }}
  {s + 0.6:.2f}% {{ opacity: 0.75; transform: translate(10px, 2px); }}
  {s + 1.4:.2f}% {{ opacity: 0; transform: translate(0, 0); }}
  {p_out1:.2f}% {{ opacity: 0; transform: translate(0, 0); }}
  {p_out2:.2f}% {{ opacity: 0.85; transform: translate(14px, -2px); }}
  {min(100.0, e):.2f}%, 100% {{ opacity: 0; transform: translate(0, 0); }}
}}
@keyframes glitchB_{i} {{
  0%, {max(0.0, s - 0.3):.2f}% {{ opacity: 0; transform: translate(0, 0); }}
  {s + 0.2:.2f}% {{ opacity: 0.85; transform: translate(14px, 2px); }}
  {s + 0.9:.2f}% {{ opacity: 0.7; transform: translate(-12px, -1px); }}
  {s + 1.6:.2f}% {{ opacity: 0; transform: translate(0, 0); }}
  {p_out1 + 0.2:.2f}% {{ opacity: 0; transform: translate(0, 0); }}
  {p_out2 + 0.1:.2f}% {{ opacity: 0.85; transform: translate(-14px, 2px); }}
  {min(100.0, e):.2f}%, 100% {{ opacity: 0; transform: translate(0, 0); }}
}}""")

        data_uri = f"data:image/jpeg;base64,{b64}"
        defs_images.append(
            f'<image id="img_{i}" href="{data_uri}" xlink:href="{data_uri}" '
            f'x="0" y="0" width="{WIDTH}" height="{HEIGHT}" preserveAspectRatio="xMidYMid slice" />'
        )
        slides_svg.append(f"""
    <g style="animation: slide_{i} {dur}s linear infinite;">
      <use href="#img_{i}" xlink:href="#img_{i}" filter="url(#holoTint)" />
    </g>
    <g clip-path="url(#sliceTop)" style="animation: glitchA_{i} {dur}s linear infinite;">
      <use href="#img_{i}" xlink:href="#img_{i}" filter="url(#glitchCyan)" />
    </g>
    <g clip-path="url(#sliceMid)" style="animation: glitchB_{i} {dur}s linear infinite;">
      <use href="#img_{i}" xlink:href="#img_{i}" filter="url(#glitchMagenta)" />
    </g>""")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}">
  <defs>
    {"".join(defs_images)}
    <clipPath id="frameClip">
      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="12" />
    </clipPath>
    <clipPath id="sliceTop">
      <rect x="0" y="28" width="{WIDTH}" height="52" />
      <rect x="0" y="162" width="{WIDTH}" height="32" />
    </clipPath>
    <clipPath id="sliceMid">
      <rect x="0" y="92" width="{WIDTH}" height="46" />
      <rect x="0" y="204" width="{WIDTH}" height="24" />
    </clipPath>

    <filter id="holoTint">
      <feColorMatrix type="matrix" values="
        0.78 0.05 0.08 0 0
        0.04 0.92 0.12 0 0.02
        0.06 0.12 1.08 0 0.05
        0    0    0    1 0" />
    </filter>
    <filter id="glitchCyan">
      <feColorMatrix type="matrix" values="
        0.1 0   0   0 0
        0   1.1 0.2 0 0.08
        0   0.2 1.3 0 0.12
        0   0   0   0.85 0" />
    </filter>
    <filter id="glitchMagenta">
      <feColorMatrix type="matrix" values="
        1.3 0.1 0   0 0.1
        0   0.1 0   0 0
        0.2 0   1.1 0 0.08
        0   0   0   0.85 0" />
    </filter>

    <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="2" fill="#0d1117" opacity="0.28" />
    </pattern>

    <linearGradient id="beamGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#7dcfff" stop-opacity="0" />
      <stop offset="50%" stop-color="#7dcfff" stop-opacity="0.35" />
      <stop offset="100%" stop-color="#7dcfff" stop-opacity="0" />
    </linearGradient>

    <linearGradient id="vignette" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1a1b26" stop-opacity="0.35" />
      <stop offset="55%" stop-color="#1a1b26" stop-opacity="0.15" />
      <stop offset="100%" stop-color="#1a1b26" stop-opacity="0.88" />
    </linearGradient>
  </defs>

  <style>
    .hud-title {{ font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 32px; font-weight: 800; letter-spacing: 3px; }}
    .hud-sub {{ font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 12px; font-weight: 600; letter-spacing: 2px; }}
    .hud-meta {{ font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 10px; font-weight: 600; letter-spacing: 1px; }}
    .beam {{ animation: scanSweep 4.5s linear infinite; }}
    .blink {{ animation: recBlink 1.4s steps(2, start) infinite; }}
    @keyframes scanSweep {{
      0% {{ transform: translateY(-50px); }}
      100% {{ transform: translateY({HEIGHT + 50}px); }}
    }}
    @keyframes recBlink {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.2; }}
    }}
    {"".join(css)}
  </style>

  <g clip-path="url(#frameClip)">
    <rect width="{WIDTH}" height="{HEIGHT}" fill="#1a1b26" />
    {"".join(slides_svg)}
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#scanlines)" />
    <rect class="beam" x="0" y="0" width="{WIDTH}" height="46" fill="url(#beamGrad)" />
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#vignette)" />

    <path d="M 16 36 L 16 16 L 36 16 M {WIDTH - 36} 16 L {WIDTH - 16} 16 L {WIDTH - 16} 36 M 16 {HEIGHT - 36} L 16 {HEIGHT - 16} L 36 {HEIGHT - 16} M {WIDTH - 36} {HEIGHT - 16} L {WIDTH - 16} {HEIGHT - 16} L {WIDTH - 16} {HEIGHT - 36}" fill="none" stroke="#7dcfff" stroke-width="2" opacity="0.85" />

    <circle cx="34" cy="32" r="3.5" fill="#f7768e" class="blink" />
    <text x="44" y="36" class="hud-meta" fill="#c0caf5">HOLOGRAM FEED // 05 FRAMES</text>
    <text x="{WIDTH - 30}" y="36" text-anchor="end" class="hud-meta" fill="#7dcfff">SYS.STATUS: ONLINE</text>

    <text x="30" y="{HEIGHT - 42}" class="hud-title" fill="#c0caf5">NDYEES</text>
    <text x="32" y="{HEIGHT - 22}" class="hud-sub" fill="#7dcfff">FULLSTACK WEB DEVELOPER  |  SOC ANALYST</text>
  </g>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" fill="none" stroke="#7aa2f7" stroke-opacity="0.45" />
</svg>'''


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    frames = load_five_frames()
    with open(OUTPUT_SVG, "w", encoding="utf-8") as f:
        f.write(build_hologram_svg(frames))
