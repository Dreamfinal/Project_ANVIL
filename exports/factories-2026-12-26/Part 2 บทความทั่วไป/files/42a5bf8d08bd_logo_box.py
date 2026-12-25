"""Box mode for 07 นักทำรูป: frame each generated picture, place the WCB logo, export WebP — one command.

Runs the station's own scripts (copied flat into เครื่องมือ/ next to this file) in the order the manual
asks for: wcb_resize_reframe.py (PNG 1024×576) → wcb_place_logo.py (needs PASS_READY) → wcb_export_webp.py.
The pictures stay in this job's work folders; nothing is written into out/.
Sending the WebP files on is box.py's job (`box.py images send`).

  python เครื่องมือ/logo_box.py make --image <picture 1> --image <picture 2> …

The logo sits on a backing plate picked per picture (owner, 13 Nov 2026, option B1: the logo must stand
out and not sink into the background): where the background under the logo is dark, a WCB dark-green plate
#0B281A with the gold logo (Logo WCB.png); where it is light, a cream plate #FEFAFA with the logo for light
backgrounds. The plate has rounded corners and a soft shadow; the logos keep their official colours and come
from ตัวอย่าง/ (checked by SHA-256). Output: งาน/ภาพ-01.webp, งาน/ภาพ-02.webp … (in --image order).
--family is no longer needed and is ignored (older manuals still pass it).

Exit codes: 0 done · 2 error (no WebP to send). Prints one JSON object.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

TOOLS = Path(__file__).resolve().parent
EXAMPLES = "ตัวอย่าง"
WORK = "งาน"
# the two official logos, uploaded to the box as example files (same bytes as doc/Brand Logo/ of all 24 teams)
LOGOS = {
    "dark": ("Logo WCB.png", "e3832f2a05b4d2887b9934babe58e58aed88cbf4ea271174691f543b7ed1e934"),
    "light": ("wcb-logo สำหรับพื้นหลังสีสว่าง.png", "9fad7410f310ed02abbd3899d12e9fed003e1fefe08984a62d40243e7b11b6a7"),
}
SCRIPTS = ("wcb_resize_reframe.py", "wcb_place_logo.py", "wcb_export_webp.py", "wcb_repair_subset.py")
# the logo box of the station's src/config/wcb_factory.json (801, 19, 207×51); the plate adds 12 px left/right
# and 8 px above/below, the asset (plate + shadow) is drawn in the box below, inside the same protected zone
LOGO_BOX = (801, 19, 207, 51)
ASSET_BOX = (787, 3, 236, 85)  # x, y, width, height on the 1024×576 picture
ZONE = {"x_min": 785, "x_max": 1024, "y_min": 0, "y_max": 90}
PLATES = {"dark": (11, 40, 26, 235), "light": (254, 250, 250, 240)}
DARK_BELOW = 140  # mean grey level (0–255) round the logo box under which the background counts as dark
# wcb_place_logo.py reports on "Family B", so the two plates keep the station's family names
FAMILY = {"dark": "Family B", "light": "Family L"}
SCALE = 4  # the plate is drawn 4× larger and shrunk, for smooth corners


class LogoError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise LogoError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args, what):
    """Run one station script with this Python; its last stdout line is JSON."""
    done = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    try:
        result = json.loads(done.stdout) if done.stdout.strip().startswith("{") else json.loads(lines[-1])
    except (ValueError, IndexError):
        result = None
    if done.returncode != 0 or not isinstance(result, dict):
        detail = (done.stderr.strip().splitlines() or lines or ["no output"])[-1]
        raise LogoError(f"{what} failed: {detail[:300]}")
    return result


def background_grey(picture):
    """Mean grey level of the 1024×576 picture just round the logo box."""
    from PIL import Image, ImageStat
    x, y, w, h = LOGO_BOX
    with Image.open(picture) as image:
        area = image.convert("L").crop((x - 16, max(0, y - 12), min(1024, x + w + 16), y + h + 12))
        return ImageStat.Stat(area).mean[0]


def plate_logo(source, tone, target):
    """Rounded plate with a soft shadow and the official logo on it, drawn at its final size in ASSET_BOX.
    The four corner pixels keep alpha 1 so wcb_place_logo's alpha crop keeps the whole canvas (placed 1:1)."""
    from PIL import Image, ImageDraw, ImageFilter
    lx, ly, lw, lh = LOGO_BOX
    ax, ay, aw, ah = ASSET_BOX
    px0, py0, px1, py1 = lx - 12 - ax, ly - 8 - ay, lx + lw + 12 - ax, ly + lh + 8 - ay
    big = Image.new("RGBA", (aw * SCALE, ah * SCALE), (0, 0, 0, 0))
    shadow = Image.new("RGBA", big.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((px0 * SCALE, (py0 + 2) * SCALE, px1 * SCALE, (py1 + 2) * SCALE),
                                             radius=12 * SCALE, fill=(0, 0, 0, 110))
    big.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(3 * SCALE)))
    ImageDraw.Draw(big).rounded_rectangle((px0 * SCALE, py0 * SCALE, px1 * SCALE, py1 * SCALE),
                                          radius=12 * SCALE, fill=PLATES[tone])
    canvas = big.resize((aw, ah), Image.LANCZOS)
    with Image.open(source) as image:
        logo = image.convert("RGBA")
    alpha = logo.getchannel("A").point(lambda v: 0 if v < 40 else v)
    logo.putalpha(alpha)
    logo = logo.crop(alpha.getbbox()).resize((lw, lh), Image.LANCZOS)
    canvas.alpha_composite(logo, (lx - ax, ly - ay))
    edge = canvas.load()
    for cx, cy in ((0, 0), (aw - 1, 0), (0, ah - 1), (aw - 1, ah - 1)):
        r, g, b, a = edge[cx, cy]
        edge[cx, cy] = (r, g, b, max(a, 1))
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(target, "PNG")


def config_for(assets):
    ax, ay, aw, ah = ASSET_BOX
    place = {"x": ax, "y": ay, "width": aw, "height": ah, "rotation_degrees": 0, "protected_zone": dict(ZONE)}
    families = {FAMILY[tone]: {**place, "asset": asset} for tone, asset in assets.items()}
    return {"workflow_version": "article-image-creator-wcb-logo-1", "production_policy": {"canvas": [1024, 576]},
            "station_input_roots": {"LOGO_SCRIPT": "process/{job_id}/logo-placer/input"},
            "logo": {"canvas": [1024, 576], "asset": assets["dark"], "families": families}}


def make(images, root):
    require(images, "give at least one --image")
    for name in SCRIPTS:
        require((TOOLS / name).is_file(), f"{name} is missing next to logo_box.py in เครื่องมือ/")
    logos = {}
    for tone, (name, digest) in LOGOS.items():
        path = root / EXAMPLES / name
        require(path.is_file(), f"logo {EXAMPLES}/{name} is missing: upload it to the box as an example file")
        require(sha256(path) == digest, f"logo {EXAMPLES}/{name} is not the official file (SHA-256 differs)")
        logos[tone] = path
    sources = []
    for image in images:
        given = Path(image).expanduser()  # `~/.codex/…` is not expanded when no shell runs the command
        path = given if given.is_absolute() else (root / given).resolve()
        require(path.is_file(), f"picture not found: {image}")
        sources.append(path)

    job = f"box{time.strftime('%Y%m%d%H%M%S')}-{len(images)}"
    base = root / "process" / job
    while base.exists():
        job += "x"
        base = root / "process" / job
    base.mkdir(parents=True)
    prompts = [f"Prompt{i}" for i in range(1, len(images) + 1)]
    framed = base / "logo-placer" / "input"
    for prompt, source in zip(prompts, sources):
        run([TOOLS / "wcb_resize_reframe.py", "--input", source, "--output", framed / f"{prompt}.png"],
            f"framing {source.name}")

    tones = ["dark" if background_grey(framed / f"{prompt}.png") < DARK_BELOW else "light" for prompt in prompts]
    assets = {}
    for tone in PLATES:  # both, always: the placing script reads every family of the config
        asset = base / f"logo-plate-{tone}.png"
        plate_logo(logos[tone], tone, asset)
        assets[tone] = asset.relative_to(root).as_posix()
    config = base / "wcb_factory.json"
    config.write_text(json.dumps(config_for(assets), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    card = base / "project-manager" / "report-daily" / "job-card.json"
    card.parent.mkdir(parents=True, exist_ok=True)
    card.write_text(json.dumps({"job_id": job, "required_set": prompts,
                                "family_by_prompt": {p: FAMILY[t] for p, t in zip(prompts, tones)}},
                               ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    placed = run([TOOLS / "wcb_place_logo.py", "--job-id", job, "--job-card", card, "--workspace", root,
                  "--config", config, "--next-station", "NONE"], "placing the logo")
    require(placed.get("status") == "PASS_READY",
            f"placing the logo did not pass: {placed.get('status')} {placed.get('blocked') or ''}".strip())

    out = root / WORK
    out.mkdir(parents=True, exist_ok=True)
    webps = []
    for number, prompt in enumerate(prompts, 1):
        target = out / f"ภาพ-{number:02d}.webp"
        result = run([TOOLS / "wcb_export_webp.py", "--input", base / "logo-placer" / "output" / f"{prompt}.png",
                      "--output", target], f"exporting picture {number}")
        require(result.get("status") == "PASS", f"exporting picture {number} failed: {result.get('error')}")
        webps.append(target.relative_to(root).as_posix())
    return {"status": "ok", "webp": webps, "logo": "PASS_READY", "logo_plates": tones,
            "next": "python เครื่องมือ/box.py images send --lane <lane> " + " ".join(f"--image {w}" for w in webps)}


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="logo_box.py", description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["make"])
    parser.add_argument("--image", action="append", default=[])
    parser.add_argument("--family", action="append", default=[], help=argparse.SUPPRESS)  # ignored, see above
    parser.add_argument("--root", default=".", help=argparse.SUPPRESS)  # the job folder (tests only)
    try:
        args = parser.parse_args(argv)
        result, code = make(args.image, Path(args.root).resolve()), 0
    except SystemExit as stop:
        result, code = {"status": "error", "error": f"bad command (exit {stop.code}): see logo_box.py --help"}, 2
    except (LogoError, OSError, ValueError) as error:
        result, code = {"status": "error", "error": str(error) or type(error).__name__}, 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
