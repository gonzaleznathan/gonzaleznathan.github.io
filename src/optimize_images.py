"""Regenerate the small WebP copies in assets/img from the originals in images/. Needs Pillow."""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets/img"
JOBS = {
    "monogram": ("bd8ac519-9229-46f8-837a-2e1fb7d65278.webp", 440),
    "llm-evaluation-lab": ("llm_evaluation.jpg", 1110),
    "nba": ("Screenshot_nba.png", 740),
    "movies": ("Screenshot_movies.png", 740),
    "imputation": ("Screenshot_impute.png", 740),
    "mushroom": ("Screenshot_mushroom.png", 740),
    "emotion": ("Screenshot_emotion.png", 740),
    "covid": ("Screenshot_covid.png", 740),
}

for name, (source, width) in JOBS.items():
    image = Image.open(ROOT / "images" / source).convert("RGB")
    image.thumbnail((width, width))
    image.save(OUT / f"{name}.webp", quality=80, method=6)
