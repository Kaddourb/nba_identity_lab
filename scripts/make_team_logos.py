"""Generate the app's team emblems in ``team_logos/`` (original designs, no official logo).

Each emblem is a circle in the team's colours (``TEAM_COLORS`` of the app), with the team's
abbreviation, its nickname in a band and faint basketball seams. Text colours are chosen to stay
readable (contrast ratio >= 3). ``_NBA_logo.png`` is a neutral league emblem.

    uv run python scripts/make_team_logos.py

Uses the Bahnschrift font shipped with Windows (``FONT``); change it on another system.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from nba_identity_lab.app.data import LOGO_FILES, TEAM_COLORS

OUT = Path(__file__).parents[1] / "team_logos"
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
SIZE, SCALE = 512, 4  # drawn 4x larger, then downsampled for smooth edges
NICKNAMES = {
    "ATL": "HAWKS", "BOS": "CELTICS", "BKN": "NETS", "CHA": "HORNETS", "CHI": "BULLS",
    "CLE": "CAVALIERS", "DAL": "MAVERICKS", "DEN": "NUGGETS", "DET": "PISTONS",
    "GSW": "WARRIORS", "HOU": "ROCKETS", "IND": "PACERS", "LAC": "CLIPPERS", "LAL": "LAKERS",
    "MEM": "GRIZZLIES", "MIA": "HEAT", "MIL": "BUCKS", "MIN": "TIMBERWOLVES", "NOP": "PELICANS",
    "NYK": "KNICKS", "OKC": "THUNDER", "ORL": "MAGIC", "PHI": "76ERS", "PHX": "SUNS",
    "POR": "TRAIL BLAZERS", "SAC": "KINGS", "SAS": "SPURS", "TOR": "RAPTORS", "UTA": "JAZZ",
    "WAS": "WIZARDS",
}  # fmt: skip
LEAGUE = ("PRO", "BASKETBALL", "#1E2A3E", "#E8C766")

Color = tuple[int, int, int]


def rgb(value: str) -> Color:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def luminance(color: Color) -> float:
    channels = [c / 255 for c in color]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: Color, b: Color) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def readable(background: Color, preferred: Color) -> Color:
    """``preferred`` if it reads on ``background``, else white or near-black, whichever reads."""
    if contrast(background, preferred) >= 3:
        return preferred
    return max([(255, 255, 255), (17, 20, 24)], key=lambda c: contrast(background, c))


def font(px: int) -> ImageFont.FreeTypeFont:
    face = ImageFont.truetype(FONT, px * SCALE)
    face.set_variation_by_axes([700, 75])  # bold, condensed
    return face


def centered(draw: ImageDraw.ImageDraw, x: float, y: float, text: str, face, fill) -> None:
    left, top, right, bottom = draw.textbbox((0, 0), text, font=face)
    draw.text(
        (x - (right - left) / 2 - left, y - (bottom - top) / 2 - top), text, fill=fill, font=face
    )


def emblem(abbr: str, nickname: str, primary: str, secondary: str) -> Image.Image:
    w = SIZE * SCALE
    c, outer = w / 2, 240 * SCALE
    field, inner = outer - 18 * SCALE, outer - 32 * SCALE
    main, accent = rgb(primary), rgb(secondary)
    image = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse([c - outer, c - outer, c + outer, c + outer], fill=accent)
    draw.ellipse([c - field, c - field, c + field, c + field], fill=main)

    # Ball seams on their own layer, clipped to the field.
    seams = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    lines = ImageDraw.Draw(seams)
    tone, width = (*accent, 60), 7 * SCALE
    lines.line([c, c - field, c, c + field], fill=tone, width=width)
    lines.line([c - field, c, c + field, c], fill=tone, width=width)
    lines.arc([c - field * 1.55, c - field, c + field * 0.25, c + field], -60, 60, tone, width)
    lines.arc([c - field * 0.25, c - field, c + field * 1.55, c + field], 120, 240, tone, width)
    mask = Image.new("L", (w, w), 0)
    ImageDraw.Draw(mask).ellipse([c - field, c - field, c + field, c + field], fill=255)
    seams.putalpha(ImageChops.multiply(seams.getchannel("A"), mask))
    image.alpha_composite(seams)

    draw = ImageDraw.Draw(image)
    draw.ellipse([c - inner, c - inner, c + inner, c + inner], outline=(*accent, 120),
                 width=4 * SCALE)  # fmt: skip
    centered(draw, c, c - 22 * SCALE, abbr, font(150), readable(main, accent))
    band = accent if contrast(main, accent) >= 3 else readable(main, accent)
    y, half = c + 78 * SCALE, 27 * SCALE
    draw.rounded_rectangle([c - 175 * SCALE, y - half, c + 175 * SCALE, y + half],
                           radius=12 * SCALE, fill=band)  # fmt: skip
    centered(draw, c, y, nickname, font(38 if len(nickname) <= 9 else 30), readable(band, main))
    return image.resize((SIZE, SIZE), Image.LANCZOS)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for abbr, stem in LOGO_FILES.items():
        primary, secondary = TEAM_COLORS[abbr]
        emblem(abbr, NICKNAMES[abbr], primary, secondary).save(OUT / f"{stem}.png")
    emblem(*LEAGUE).save(OUT / "_NBA_logo.png")
    print(f"{len(LOGO_FILES) + 1} emblems written to {OUT}")


if __name__ == "__main__":
    main()
