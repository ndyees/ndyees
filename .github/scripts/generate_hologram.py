import base64
import io
import os
from PIL import Image, ImageDraw, ImageOps

PHOTO_DIR = "assets/photos"
OUTPUT_SVG = "assets/hologram-header.svg"
WIDTH, HEIGHT = 960, 300
SUPPORTED_EXT = (".jpg", ".jpeg", ".png", ".webp")


def make_placeholder(index):
    img = Image.new("RGB", (WIDTH, HEIGHT), (22, 24, 38))
    draw = ImageDraw.Draw(img)
    for x in range(0, WIDTH, 40):
        draw.line([(x, 0), (x, HEIGHT)], fill=(35, 42, 66), width=1)
    for y in range(0, HEIGHT, 40):
        draw.line([(0, y), (WIDTH, y)], fill=(35, 42, 66), width=1)
    accent = [(122, 162, 247), (125, 207, 255), (187, 154, 247), (158, 206, 106), (247, 118, 142)][index % 5]
    draw.rectangle([28, 28, WIDTH - 28, HEIGHT - 28], outline=accent, width=2)
    return img


def encode_image(img):
    fitted = ImageOps.fit(img.convert("RGB"), (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    fitted.save(buf, format="JPEG", quality=78, optimize=True)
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
    dur = 20.0  # 4 detik per foto (total 20 detik)
    css = []
    slides_svg = []

    for i, b64 in enumerate(frames):
        s = i * (100.0 / n)       # mulai tampil
        e = (i + 1) * (100.0 / n) # selesai tampil
        p_in1 = s + 0.8
        p_in2 = s + 1.8
        p_mid = s + 10.0
        p_out1 = e - 1.6
        p_out2 = e - 0.6

        # Animasi utama tiap foto + hologram flicker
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

        # Animasi RGB Glitch Chromatic Split saat transisi masuk & keluar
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
        slides_svg.append(f"""
    <g style="animation: slide_{i} {dur}s linear infinite;">
      <image href="{data_uri}" x="0" y="0" width="{WIDTH}" height="{HEIGHT}" preserveAspectRatio="xMidYMid slice" filter="url(#holoTint)" />
    </g>
    <g clip-path="url(#sliceTop)" style="animation: glitchA_{i} {dur}s linear infinite;">
      <image href="{data_uri}" x="0" y="0" width="{WIDTH}" height="{HEIGHT}" preserveAspectRatio="xMidYMid slice" filter="url(#glitchCyan)" />
    </g>
    <g clip-path="url(#sliceMid)" style="animation: glitchB_{i} {dur}s linear infinite;">
      <image href="{data_uri}" x="0" y="0" width="{WIDTH}" height="{HEIGHT}" preserveAspectRatio="xMidYMid slice" filter="url(#glitchMagenta)" />
    </g>""")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}">
  <defs>
    <clipPath id="frameClip">
      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="14" />
    </clipPath>
    <clipPath id="sliceTop">
      <rect x="0" y="35" width="{WIDTH}" height="62" />
      <rect x="0" y="195" width="{WIDTH}" height="38" />
    </clipPath>
    <clipPath id="sliceMid">
      <rect x="0" y="110" width="{WIDTH}" height="55" />
      <rect x="0" y="245" width="{WIDTH}" height="28" />
    </clipPath>

    <!-- Hologram cool tint -->
    <filter id="holoTint">
      <feColorMatrix type="matrix" values="
        0.78 0.05 0.08 0 0
        0.04 0.92 0.12 0 0.02
        0.06 0.12 1.08 0 0.05
        0    0    0    1 0" />
    </filter>
    <!-- Cyan RGB split -->
    <filter id="glitchCyan">
      <feColorMatrix type="matrix" values="
        0.1 0   0   0 0
        0   1.1 0.2 0 0.08
        0   0.2 1.3 0 0.12
        0   0   0   0.85 0" />
    </filter>
    <!-- Magenta/Red RGB split -->
    <filter id="glitchMagenta">
      <feColorMatrix type="matrix" values="
        1.3 0.1 0   0 0.1
        0   0.1 0   0 0
        0.2 0   1.1 0 0.08
        0   0   0   0.85 0" />
    </filter>

    <!-- Scanline pattern -->
    <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="2" fill="#0d1117" opacity="0.28" />
    </pattern>

    <!-- Scanner beam gradient -->
    <linearGradient id="beamGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#7dcfff" stop-opacity="0" />
      <stop offset="50%" stop-color="#7dcfff" stop-opacity="0.35" />
      <stop offset="100%" stop-color="#7dcfff" stop-opacity="0" />
    </linearGradient>

    <!-- Bottom vignette -->
    <linearGradient id="vignette" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1a1b26" stop-opacity="0.35" />
      <stop offset="55%" stop-color="#1a1b26" stop-opacity="0.15" />
      <stop offset="100%" stop-color="#1a1b26" stop-opacity="0.88" />
    </linearGradient>
  </defs>

  <style>
    .hud-title {{ font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 36px; font-weight: 800; letter-spacing: 3px; }}
    .hud-sub {{ font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 13px; font-weight: 600; letter-spacing: 2px; }}
    .hud-meta {{ font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 11px; font-weight: 600; letter-spacing: 1px; }}
    .beam {{ animation: scanSweep 4.5s linear infinite; }}
    .blink {{ animation: recBlink 1.4s steps(2, start) infinite; }}
    @keyframes scanSweep {{
      0% {{ transform: translateY(-60px); }}
      100% {{ transform: translateY({HEIGHT + 60}px); }}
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
    <rect class="beam" x="0" y="0" width="{WIDTH}" height="52" fill="url(#beamGrad)" />
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#vignette)" />

    <!-- Cyber HUD Frame -->
    <path d="M 18 42 L 18 18 L 42 18 M {WIDTH - 42} 18 L {WIDTH - 18} 18 L {WIDTH - 18} 42 M 18 {HEIGHT - 42} L 18 {HEIGHT - 18} L 42 {HEIGHT - 18} M {WIDTH - 42} {HEIGHT - 18} L {WIDTH - 18} {HEIGHT - 18} L {WIDTH - 18} {HEIGHT - 42}" fill="none" stroke="#7dcfff" stroke-width="2" opacity="0.85" />

    <!-- Top HUD Status -->
    <circle cx="38" cy="36" r="4" fill="#f7768e" class="blink" />
    <text x="50" y="40" class="hud-meta" fill="#c0caf5">HOLOGRAM FEED // 05 FRAMES</text>
    <text x="{WIDTH - 34}" y="40" text-anchor="end" class="hud-meta" fill="#7dcfff">SYS.STATUS: ONLINE</text>

    <!-- Bottom Identity Overlay -->
    <text x="36" y="{HEIGHT - 50}" class="hud-title" fill="#c0caf5">NDYEES</text>
    <text x="38" y="{HEIGHT - 28}" class="hud-sub" fill="#7dcfff">FULLSTACK WEB DEVELOPER  |  SOC ANALYST</text>
  </g>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="14" fill="none" stroke="#7aa2f7" stroke-opacity="0.45" />
</svg>'''


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    frames = load_five_frames()
    with open(OUTPUT_SVG, "w", encoding="utf-8") as f:
        f.write(build_hologram_svg(frames))
