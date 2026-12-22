import json
import os

print("[Node 1] Parsing Video Script...")

# The Master Script (In a real app, this comes from a database)
video_script = {
    "title": "Koragajja - The Divine Guardian of Tulunadu",
    "scenes": [
        {
            "id": 1,
            "narration": "Koragajja stood as the fearless guardian of justice, protecting devotees with divine strength and compassion.",
            "visual_prompt": "Koragajja Daiva, strong expressive face, intense compassionate eyes, traditional red and white ritual face paint, bright red kumkum mark on forehead, long dark flowing hair, deep brown complexion, divine spiritual aura, fearless guardian personality, cinematic lighting, ultra realistic, highly detailed"
        },
        {
            "id": 2,
            "narration": "His sacred appearance radiated power through ancient Tulunadu traditions.",
            "visual_prompt": "Koragajja wearing traditional red ceremonial costume with gold borders, elaborate Tulunadu Daiva attire, large gold necklaces, layered bead garlands, armlets, bangles, waist ornaments, cowrie shell decorations, jasmine flowers, marigold garlands, hibiscus flowers, cinematic spiritual portrait"
        },
        {
            "id": 3,
            "narration": "Sacred symbols and ornaments reflected his divine presence.",
            "visual_prompt": "Koragajja adorned with ritual crown, sacred shell ornaments, white and red body paint, traditional jewelry, glowing spiritual energy, intricate ceremonial details, divine warrior appearance, ultra detailed cinematic composition"
        },
        {
            "id": 4,
            "narration": "In his hands he carried the symbols of protection and justice.",
            "visual_prompt": "Koragajja holding sacred ritual sword in right hand, ceremonial bell in left hand, powerful guardian stance, divine authority, mystical energy, dramatic lighting, cinematic Daiva worship scene"
        },
        {
            "id": 5,
            "narration": "His feet moved to the rhythm of sacred traditions.",
            "visual_prompt": "Koragajja barefoot with traditional anklets and ritual bells, flower petals scattered around feet, sacred ceremonial ground, glowing oil lamps, intricate details, spiritual atmosphere, cinematic close-up"
        },
        {
            "id": 6,
            "narration": "The sacred surroundings illuminated his divine form.",
            "visual_prompt": "Koragajja standing in temple courtyard, rows of glowing diyas, incense smoke drifting through air, flower offerings, temple pillars, coconut trees in background, devotees in distance, warm golden lighting, mystical atmosphere, cinematic wide shot"
        },
        {
            "id": 7,
            "narration": "The divine guardian watched over the land with eternal grace.",
            "visual_prompt": "Koragajja full body portrait, red ceremonial costume, sacred face paint, kumkum mark, gold jewelry, cowrie shell ornaments, sword and bell, glowing diyas, incense smoke, divine aura, cinematic masterpiece, ultra realistic, epic spiritual scene"
        }
    ]
}

os.makedirs("/app/output", exist_ok=True)
with open("/app/output/scenes.json", "w") as f:
    json.dump(video_script, f, indent=4)

print("[Node 1] Script broken into 2 scenes. Saved to shared volume.")