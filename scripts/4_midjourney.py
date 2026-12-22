import os
import re
import sys
import json
import logging
from PIL import Image

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from huggingface_hub import InferenceClient

# ---------------------------------------------------------------------------
# Node 4 — Image Generation Pipeline (Hugging Face Inference API)
#
# Migrated to use huggingface_hub's InferenceClient for serverless generation.
# Handles authentication, retries, and network routing natively.
# ---------------------------------------------------------------------------

INPUT_SCENES = "/app/output/scenes.json"
INPUT_REFS = "/app/output/references.json"
IMAGE_DIR = "/app/output/images"

# --- Credentials & provider config ---
# Ensure you generate a Read token at https://huggingface.co/settings/tokens
HF_TOKEN = os.getenv("HF_TOKEN") or os.getenv("FLUX_API_KEY") 
FLUX_MODEL = os.getenv("FLUX_MODEL", "nvidia/Cosmos3-Super-Text2Image")

# --- Output geometry: true 16:9. ---
IMG_WIDTH = int(os.getenv("IMG_WIDTH", "1344"))
IMG_HEIGHT = int(os.getenv("IMG_HEIGHT", "768"))
CINEMATIC_STYLE = os.getenv(
    "CINEMATIC_STYLE",
    "cinematic film still, dramatic lighting, shallow depth of field, 35mm",
)

HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "30"))
FALLBACK_URL = os.getenv("FALLBACK_IMAGE_URL", "https://picsum.photos/1920/1080")

# Strip Midjourney-style flags and their values from upstream prompts.
_MJ_FLAG_RE = re.compile(
    r"\s--(?:ar|v|version|style|cref|cw|q|quality|s|stylize|chaos|c|seed|no|niji|tile)"
    r"\s*\S*",
    flags=re.IGNORECASE,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Node 4] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("node4")


def build_session() -> requests.Session:
    """Session with retry/backoff for downloading fallback imagery."""
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def build_prompt(scene: dict) -> str:
    """Clean the upstream prompt and append a cinematic style hint."""
    prompt = _MJ_FLAG_RE.sub("", scene.get("visual_prompt", "")).strip()
    return f"{prompt}, {CINEMATIC_STYLE}"


def generate_image(client: InferenceClient, prompt: str, filepath: str) -> bool:
    """Invokes the serverless endpoint via huggingface_hub client."""
    try:
        # The client automatically communicates, polls, and returns a PIL Image
        # extra_headers can contain optional architectural tunings for backend providers if necessary
        image: Image.Image = client.text_to_image(
            prompt=prompt,
            model=FLUX_MODEL,
            width=IMG_WIDTH,
            height=IMG_HEIGHT
        )
        image.save(filepath, "PNG")
        log.info("  -> Saved %s.", filepath)
        return True
    except Exception as e:
        log.error("  -> Generation or save failed via Hugging Face API: %s", e)
        return False


def generate_fallback_image(session: requests.Session, filepath: str) -> bool:
    """Safety net: 16:9 placeholder so downstream Node 5 never starves."""
    log.info("  -> [Fallback] Fetching 16:9 cinematic placeholder...")
    try:
        res = session.get(FALLBACK_URL, timeout=HTTP_TIMEOUT)
        res.raise_for_status()
        content = res.content
        if not content or len(content) < 1024:
            log.error("  -> Fallback payload too small (%d bytes); rejecting.", len(content))
            return False
        with open(filepath, "wb") as f:
            f.write(content)
        return True
    except requests.RequestException as e:
        log.error("  -> Fallback download failed: %s", e)
        return False


def main() -> None:
    log.info("Booting Image Generation Pipeline (Hugging Face Hub API)...")

    if not os.path.exists(INPUT_SCENES):
        log.error("Missing scenes file: %s", INPUT_SCENES)
        sys.exit(1)

    with open(INPUT_SCENES, "r") as f:
        scenes = json.load(f)

    os.makedirs(IMAGE_DIR, exist_ok=True)
    fallback_session = build_session()

    if not HF_TOKEN:
        log.warning("No HF_TOKEN set — every scene will use the fallback.")
        client = None
    else:
        # Instantiate the serverless inference agent
        client = InferenceClient(token=HF_TOKEN)

    total = failures = 0
    for scene in scenes.get("scenes", []):
        scene_id = str(scene.get("id"))
        if not scene.get("visual_prompt"):
            log.info("Skipping Scene %s: no visual prompt.", scene_id)
            continue

        total += 1
        log.info("Processing Scene %s...", scene_id)
        filepath = os.path.join(IMAGE_DIR, f"scene_{scene_id}.png")
        prompt = build_prompt(scene)
        log.info("  -> Prompt: '%s...'", prompt[:80])

        success = False
        if client:
            # Note: Serverless text_to_image endpoints generally ignore image_prompt references.
            # If explicit character consistency (cref/image reference matching) is needed via HF,
            # you would transition this method to an Image-to-Image route or an explicit ControlNet endpoint.
            success = generate_image(client, prompt, filepath)

        if not success:
            if not generate_fallback_image(fallback_session, filepath):
                failures += 1
                log.error("  -> Scene %s produced no image at all.", scene_id)

    log.info("Done. %d scene(s) processed, %d hard failure(s). Assets in %s",
             total, failures, IMAGE_DIR)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()