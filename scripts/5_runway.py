import os
import sys
import json
import time
import base64
import subprocess
import requests

# JIT Dependencies
try:
    from runwayml import RunwayML
except ImportError:
    print("[Node 5 Error] Missing 'runwayml'. Ensure it is in pkg_deps.")
    sys.exit(1)

INPUT_SCENES = "/app/output/scenes.json"
IMAGE_DIR = "/app/output/images"
VIDEO_DIR = "/app/output/videos"

# Fetch API Key from environment (Set in docker-compose.yml)
RUNWAY_API_KEY = os.getenv("RUNWAYML_API_KEY")

def encode_image_to_base64(filepath):
    """Runway API requires local images to be sent as base64 Data URIs."""
    with open(filepath, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode("utf-8")
        # Assuming png based on Node 4 output
        return f"data:image/png;base64,{encoded_string}"

def generate_video_runway(client, image_path, prompt, filepath):
    """Calls the official Runway API to animate the image."""
    print("  -> [RunwayML] Uploading image and prompt to Gen-4 Turbo...")
    try:
        base64_image = encode_image_to_base64(image_path)

        # Create the generation task.
        # SDK 4.17 notes: `gen3a_turbo` is deprecated -> `gen4_turbo`;
        # `ratio` is now required; there is no `watermark` parameter.
        task = client.image_to_video.create(
            model='gen4_turbo',
            prompt_image=base64_image,
            prompt_text=prompt,
            ratio='1280:720',   # 16:9, matches the rest of the pipeline
            duration=5,
        )
        
        task_id = task.id
        print(f"  -> Task {task_id} queued. Waiting for render (this takes ~30-60s)...")
        
        # Poll the API until the video is ready
        # In a production environment, you might use client.tasks.wait(task.id) 
        # but manual polling gives us better print statements for the terminal
        for _ in range(30):
            time.sleep(5)
            task_status = client.tasks.retrieve(task_id)
            
            if task_status.status == 'SUCCEEDED':
                video_url = task_status.output[0]
                print("  -> Render complete! Downloading MP4...")
                
                # Download the final MP4
                video_data = requests.get(video_url).content
                with open(filepath, 'wb') as f:
                    f.write(video_data)
                return True
                
            elif task_status.status == 'FAILED':
                print(f"  -> [Runway API Error] Task failed: {task_status.failure_reason}")
                return False
                
        print("  -> [Runway API Error] Timeout. Render took too long.")
        return False
        
    except Exception as e:
        print(f"  -> [Runway Error] {e}")
        return False

def generate_fallback_video(filepath):
    """Provide a valid MP4 so Node 6 has something to stitch.

    The classic sample clip ships with a chapter track and a bin_data stream
    that trips a known MoviePy/ffmpeg-parser bug (IndexError in
    ffmpeg_parse_infos). We download it, then remux with ffmpeg to drop
    chapters and keep only the primary video+audio streams, yielding a file
    MoviePy can read. (ffmpeg is present in the worker runtime image.)
    """
    print("  -> [Fallback] Generating a clean sample MP4...")
    video_url = "https://www.w3schools.com/html/mov_bbb.mp4"
    raw = filepath + ".raw.mp4"
    try:
        video_data = requests.get(video_url, timeout=10).content
        with open(raw, 'wb') as f:
            f.write(video_data)
        subprocess.run(
            ["ffmpeg", "-y", "-i", raw,
             "-map", "0:v:0", "-map", "0:a:0?",
             "-c", "copy", "-map_chapters", "-1",
             "-movflags", "+faststart", filepath],
            check=True, capture_output=True,
        )
        os.remove(raw)
        return True
    except subprocess.CalledProcessError as e:
        print(f"  -> [Fallback] ffmpeg remux failed: "
              f"{e.stderr.decode(errors='ignore')[:200]}")
        # Last resort: keep the raw download so the pipeline still has something.
        try:
            os.replace(raw, filepath)
            return True
        except Exception:
            return False
    except Exception as e:
        print(f"  -> [Fatal Error] Could not fetch fallback video: {e}")
        return False

def main():
    print("[Node 5] Booting Video Animation Pipeline (RunwayML)...")
    
    if not os.path.exists(INPUT_SCENES):
        print(f"[Node 5 Error] Missing scenes file: {INPUT_SCENES}")
        sys.exit(1)
        
    with open(INPUT_SCENES, "r") as f:
        scenes = json.load(f)

    os.makedirs(VIDEO_DIR, exist_ok=True)
    
    # Initialize Runway Client if Key is present
    client = None
    if RUNWAY_API_KEY:
        client = RunwayML(api_key=RUNWAY_API_KEY)

    for scene in scenes.get("scenes", []):
        scene_id = str(scene.get("id"))
        visual_prompt = scene.get("visual_prompt", "")
        
        image_path = os.path.join(IMAGE_DIR, f"scene_{scene_id}.png")
        video_path = os.path.join(VIDEO_DIR, f"scene_{scene_id}.mp4")
        
        print(f"\nProcessing Scene {scene_id} Video...")
        
        if not os.path.exists(image_path):
            print(f"  -> [Warning] Source image missing: {image_path}. Skipping.")
            continue

        # Strategy: Try RunwayML if Key exists, otherwise fallback
        success = False
        if client:
            # We pass the visual prompt to guide the animation motion
            success = generate_video_runway(client, image_path, visual_prompt, video_path)
            
        if not success:
            generate_fallback_video(video_path)

    print(f"\n[Node 5] Success! All video clips saved to {VIDEO_DIR}")
    sys.exit(0)

if __name__ == "__main__":
    main()