"""`ytvc imagine`: free AI pictures made on this Mac (FLUX.1 schnell, 4-bit, via mflux) for scenes with "ai"."""
from datetime import datetime
from pathlib import Path

from PIL import Image

from . import story as story_mod
from .errors import PackError
from .pack import PACK, scene_files

MODEL = "dhairyashil/FLUX.1-schnell-mflux-4bit"    # Apache-2.0 copy of FLUX.1 schnell, no account needed (9.6 GB)
BASE_MODEL = "schnell"
STEPS = 4
GEN_W, GEN_H = 1360, 768                            # 16:9-ish, multiples of 16; upscaled to 1920x1080
OUT_W, OUT_H = 1920, 1080
DEFAULT_STYLE = "cinematic digital painting, soft dramatic light, rich detail, 16:9 film still, no text, no words"
LOG = "AI pictures.txt"


class FluxEngine:
    """Loads FLUX.1 schnell once (downloads it the first time) and draws pictures from prompts."""

    def __init__(self):
        self._flux = None

    def _load(self):
        try:
            from mflux.models.common.config import ModelConfig
            from mflux.models.flux.variants.txt2img.flux import Flux1
        except ImportError:
            raise PackError("AI pictures need mflux: run  .venv/bin/pip install -e \".[ai]\"") from None
        self._flux = Flux1(model_config=ModelConfig.from_name(model_name=MODEL, base_model=BASE_MODEL))

    def draw(self, prompt, seed, width=GEN_W, height=GEN_H):
        """
        Makes one picture.

        Parameters:
        prompt (str): What the picture shows, with the style.
        seed (int): Same prompt + seed gives the same picture.

        Returns:
        Image: RGB picture of width x height.
        """
        if self._flux is None:
            self._load()
        out = self._flux.generate_image(seed=seed, prompt=prompt, width=width, height=height,
                                        num_inference_steps=STEPS)
        return out.image.convert("RGB")


def prompt_for(ai, style):
    """The scene's prompt followed by the story's style (story.json "ai_style", or the default)."""
    text = ai if isinstance(ai, str) else ai["prompt"]
    return f"{text.strip().rstrip('.')}. {style or DEFAULT_STYLE}"


def seed_for(ai, scene):
    return ai.get("seed", scene) if isinstance(ai, dict) else scene


def finish(im):
    """Scales a picture to cover 1920x1080 and crops the middle."""
    s = max(OUT_W / im.width, OUT_H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - OUT_W) // 2, (im.height - OUT_H) // 2
    return im.crop((x, y, x + OUT_W, y + OUT_H))


def imagine(folder, engine=None, only=None, log=print):
    """
    Makes the AI pictures of a story: "Scene N.jpg" in the story folder for every scene with "ai".

    A scene that already has a file is skipped, never replaced (Premiere may be using it). Every picture made is
    noted in "Pack Media/AI pictures.txt" with its seed and prompt, so it can be made again exactly.

    Parameters:
    folder (Path): The story folder.
    engine (FluxEngine | None): The picture maker (tests pass a fake one).
    only (set[int] | None): Scene numbers to do; None does all.
    log (callable): Progress output.

    Returns:
    tuple[list[Path], list[int]]: Pictures written, and scene numbers skipped because a file exists.
    """
    folder = Path(folder)
    st = story_mod.load(folder / "story.json")
    todo = [sc for sc in st.scenes if sc.ai and (not only or sc.scene in only)]
    if not todo:
        raise PackError("No scene has an \"ai\" entry" + (f" among {sorted(only)}" if only else "") + ".")
    engine = engine or FluxEngine()
    existing = scene_files(folder)
    (folder / PACK).mkdir(exist_ok=True)
    record = folder / PACK / LOG
    written, skipped = [], []
    for i, sc in enumerate(todo, 1):
        if sc.scene in existing:
            skipped.append(sc.scene)
            continue
        prompt, seed = prompt_for(sc.ai, st.ai_style), seed_for(sc.ai, sc.scene)
        log(f"Scene {sc.scene} ({i}/{len(todo)}): drawing...")
        out = folder / f"Scene {sc.scene}.jpg"
        finish(engine.draw(prompt, seed)).save(out, quality=92)
        with open(record, "a") as fh:
            fh.write(f"{datetime.now():%Y-%m-%d %H:%M}  Scene {sc.scene}  seed {seed}\n  {prompt}\n")
        written.append(out)
    return written, skipped
