import os
import sys
import json

# JIT Dependencies
try:
    # MoviePy v2.x: the `moviepy.editor` namespace was REMOVED — import from `moviepy`.
    from moviepy import (
        VideoFileClip,
        AudioFileClip,
        concatenate_videoclips,
        CompositeAudioClip,
    )
    # v2: effects live in these packages as CLASSES (no more `.fx.all`).
    import moviepy.video.fx as vfx
    import moviepy.audio.fx as afx
except ImportError:
    print("[Node 6 Error] Missing/incompatible 'moviepy'. Pin 'moviepy>=2.0' in pkg_deps.")
    sys.exit(1)

INPUT_SCENES = "/app/output/scenes.json"
AUDIO_DIR = "/app/output/audio"
VIDEO_DIR = "/app/output/videos"
OUTPUT_FILE = "/app/output/FINAL_YOUTUBE_VIDEO.mp4"


def main():
    print("[Node 6] Booting Final Render Engine (MoviePy v2)...")

    if not os.path.exists(INPUT_SCENES):
        print(f"[Node 6 Error] Missing scenes file: {INPUT_SCENES}")
        sys.exit(1)

    with open(INPUT_SCENES, "r") as f:
        scenes = json.load(f)

    video_clips = []
    opened = []  # every source clip we open — closed in finally to free ffmpeg procs

    # 1. Process each scene
    for scene in scenes.get("scenes", []):
        scene_id = str(scene.get("id"))

        vid_path = os.path.join(VIDEO_DIR, f"scene_{scene_id}.mp4")
        aud_path = os.path.join(AUDIO_DIR, f"scene_{scene_id}.mp3")

        if not os.path.exists(vid_path):
            print(f"  -> [Warning] Missing video for Scene {scene_id}. Skipping.")
            continue

        print(f"  -> Assembling Scene {scene_id}...")
        clip = VideoFileClip(vid_path)
        opened.append(clip)

        # Attach voiceover if present
        if os.path.exists(aud_path):
            voiceover = AudioFileClip(aud_path)
            opened.append(voiceover)

            if voiceover.duration > clip.duration:
                print(f"     * Audio longer than video. Looping video to {voiceover.duration:.1f}s.")
                # v2: clip.fx(vfx.loop, ...) -> clip.with_effects([vfx.Loop(...)])
                clip = clip.with_effects([vfx.Loop(duration=voiceover.duration)])
            else:
                # v2: clip.subclip(...) -> clip.subclipped(...)
                clip = clip.subclipped(0, voiceover.duration)

            clip = clip.with_audio(voiceover)  # v2: set_audio -> with_audio
        else:
            print(f"     * No voiceover found for Scene {scene_id}.")

        video_clips.append(clip)

    if not video_clips:
        print("[Node 6 Error] No valid video clips found to render!")
        sys.exit(1)

    final_video = None
    try:
        # 2. Concatenate all scenes together
        print("\n  -> Concatenating all scenes into timeline...")
        final_video = concatenate_videoclips(video_clips, method="compose")

        # 3. Add background music
        bg_music_path = os.path.join(AUDIO_DIR, "bg_music.mp3")
        if os.path.exists(bg_music_path):
            print("  -> Layering background music (10% volume)...")
            bg_music = AudioFileClip(bg_music_path)
            opened.append(bg_music)
            # v2: afx.audio_loop/volumex are now AudioLoop/MultiplyVolume classes
            bg_music = bg_music.with_effects([
                afx.AudioLoop(duration=final_video.duration),
                afx.MultiplyVolume(0.1),
            ])

            # BUG GUARD: final_video.audio is None if NO scene had a voiceover.
            tracks = [bg_music]
            if final_video.audio is not None:
                tracks.insert(0, final_video.audio)
            final_video = final_video.with_audio(CompositeAudioClip(tracks))

        # 4. Render to disk
        print(f"\n[Node 6] Rendering final MP4 to {OUTPUT_FILE}...")
        print("         (This may take a few minutes depending on your CPU)")
        final_video.write_videofile(
            OUTPUT_FILE,
            fps=24,
            codec="libx264",
            audio_codec="aac",
            logger=None,  # suppress the progress bar in Docker logs
        )

        print("\n==================================================")
        print("  PIPELINE COMPLETE: VIDEO SAVED TO OUTPUT FOLDER")
        print("==================================================")
    finally:
        # Close every clip to release file handles / ffmpeg subprocesses,
        # even if the render raised partway through.
        if final_video is not None:
            try:
                final_video.close()
            except Exception:
                pass
        for c in opened:
            try:
                c.close()
            except Exception:
                pass

    sys.exit(0)


if __name__ == "__main__":
    main()