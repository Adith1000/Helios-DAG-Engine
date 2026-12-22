import os
import sys
import json
import time
import requests

# JIT Dependencies
try:
    from gtts import gTTS
except ImportError:
    print("[Node 3 Error] Missing 'gTTS'. Ensure it is in pkg_deps.")
    sys.exit(1)

INPUT_FILE = "/app/output/scenes.json"
AUDIO_DIR = "/app/output/audio"
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY") # Optional

def generate_voiceover_elevenlabs(text, filepath):
    """Generates premium TTS using ElevenLabs REST API."""
    print("  -> [ElevenLabs] Generating premium voice...")
    url = "https://api.elevenlabs.io/v1/text-to-speech/21m00Tcm4TlvDq8ikWAM" # Base voice: Rachel
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": ELEVENLABS_API_KEY
    }
    data = {
        "text": text,
        "model_id": "eleven_monolingual_v1",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.5}
    }
    
    response = requests.post(url, json=data, headers=headers)
    if response.status_code == 200:
        with open(filepath, 'wb') as f:
            f.write(response.content)
        return True
    else:
        print(f"  -> [ElevenLabs Error] {response.status_code}: {response.text}")
        return False

def generate_voiceover_gtts(text, filepath):
    """Fallback: Generates free TTS using Google Translate API."""
    print("  -> [gTTS] Generating free fallback voice...")
    tts = gTTS(text=text, lang='en', slow=False)
    tts.save(filepath)

def fetch_background_music():
    """Downloads a royalty-free track so the final render has valid audio."""
    print("\n[Node 3] Fetching Background Music...")
    music_path = os.path.join(AUDIO_DIR, "bg_music.mp3")
    
    # URL to a small, free, public domain ambient track (Wikimedia Commons)
    music_url = "https://upload.wikimedia.org/wikipedia/commons/b/b5/A_Thought_-_Ambient_Background_Music.mp3"
    
    try:
        response = requests.get(music_url, timeout=10)
        response.raise_for_status()
        with open(music_path, "wb") as f:
            f.write(response.content)
        print(f"  -> Saved background music to {music_path}")
    except Exception as e:
        print(f"  -> [Warning] Failed to fetch music: {e}. Creating empty file to prevent pipeline crash.")
        # Create a dummy file so MoviePy doesn't crash in Node 6
        with open(music_path, "wb") as f:
            f.write(b"")

def main():
    print("[Node 3] Starting Audio Generation...")
    
    if not os.path.exists(INPUT_FILE):
        print(f"[Node 3 Error] Input file not found: {INPUT_FILE}")
        sys.exit(1)

    with open(INPUT_FILE, "r") as f:
        data = json.load(f)

    os.makedirs(AUDIO_DIR, exist_ok=True)

    # 1. Generate Voiceovers
    for scene in data.get("scenes", []):
        scene_id = str(scene.get("id"))
        narration = scene.get("narration", "")
        
        if not narration:
            print(f"  -> Skipping Scene {scene_id}: No narration text.")
            continue
            
        print(f"\nProcessing Scene {scene_id} Audio: '{narration[:30]}...'")
        filepath = os.path.join(AUDIO_DIR, f"scene_{scene_id}.mp3")
        
        # Strategy: Try ElevenLabs if Key exists, otherwise fallback to gTTS
        success = False
        if ELEVENLABS_API_KEY:
            success = generate_voiceover_elevenlabs(narration, filepath)
            
        if not success:
            generate_voiceover_gtts(narration, filepath)
            
        time.sleep(1) # Prevent rate limiting

    # 2. Fetch Background Music
    fetch_background_music()

    print(f"\n[Node 3] Success! All audio assets saved to {AUDIO_DIR}")
    sys.exit(0)

if __name__ == "__main__":
    main()