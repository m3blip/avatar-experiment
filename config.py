"""Experiment configuration: everything you might want to tweak lives here.

Change values here, not in app.py, so both conditions stay identical except
for the avatar.
"""

# --- Conditions ---------------------------------------------------------------
CONDITIONS = ["no_avatar", "avatar"]

# Shown in BOTH conditions so the name itself is not a confound.
ASSISTANT_NAME = "Alex"

NO_AVATAR_ICON = "assets/no_avatar.png"    # neutral grey circle with no face
CHAT_AVATAR_PATH = "assets/avatar_may_chat.png"  # May's photo, shown next to Alex's messages (avatar condition only)
# To use a different photo:  python assets/prepare_avatar.py path/to/photo.jpg
# then update AVATAR_LANDMARKS below (open the app with ?test=1&landmarks=1 to see them).

# --- Animated avatar panel (Kim & Im layout: avatar panel left, chat right) -----
# Both conditions get the same panel, voice and sound bars; the no-avatar
# condition just has no face in it (like the paper's "no appearance" videos).
AVATAR_STYLE = "character"        # "character" = animated drawn avatar figure
                                  # "photo"     = a real photo, animated (blinks, sways, talks)
# Look of the animated character. Pick a preset or add your own.
CHARACTER_PRESETS = {
    # long straight copper hair (darker at the roots), near-middle part, big smile,
    # soft oval-round face, almond eyes, gently arched brows, navy top
    "may": {
        "hairStyle": "natural", "hairLength": 215, "faceShape": "slim",
        "eyeOpen": 0.86, "eyeTilt": 1.8, "lowerLid": True, "eyeshadow": "#c98a7a",
        "browWidth": 4.6, "browArch": 0.55, "browTilt": 0.5,
        "nose": "small", "moles": [], "bigSmile": True, "bangs": False,
        "outfit": "top",
        "hat": None,              # set to "beanie" for her white knit hat
        "hatColor": "#ece7dc",
        "skin": "#f0cdb6", "skinLight": "#f9e3d3", "skinShadow": "#d3a68c",
        "hair": "#5e2e1d", "hairLight": "#2a1711", "hairEnd": "#8e4628", "hairShine": "#b97350", "brow": "#4a2c20",
        "top": "#1d3a66", "topLight": "#2f5590",
        "lip": "#e58a7f", "lipDark": "#c8645f", "blush": "#f29a94",
    },
    # wavy dark hair, warm brown skin, strong brows
    "maitri": {
        "hairStyle": "wavy", "eyeOpen": 1.0, "browWidth": 6.5, "browArch": 1.0,
        "skin": "#c08a66", "skinLight": "#d9a581", "skinShadow": "#9c6a4b",
        "hair": "#141012", "hairLight": "#3a3134", "brow": "#1b1312",
        "top": "#1c1c21", "topLight": "#34343c",
        "lip": "#c06a6c", "lipDark": "#9a4f52", "blush": "#d9826c",
    },
}
CHARACTER_PRESET = "may"
CHARACTER_COLORS = CHARACTER_PRESETS[CHARACTER_PRESET]
PANEL_HEIGHT = 470                # px
CHAT_BOX_HEIGHT = 400             # px, scrollable chat area next to the panel
VOICE_ON = True                   # read Alex's replies aloud (both conditions)
# First available voice wins; the list covers Mac, Chrome and Windows.
VOICE_PREFERENCES = ["Samantha", "Google US English", "Microsoft Aria", "Microsoft Jenny",
                     "Karen", "Moira", "Tessa"]

# Photo avatars (used when AVATAR_STYLE = "photo"). Each needs the eye and mouth
# positions in its 512x512 image so it can blink and talk.
PHOTO_AVATARS = {
    "may": {
        "path": "assets/avatar_may.png",
        "landmarks": {
            "leftEye":  {"x": 168, "y": 212, "w": 68, "h": 21},
            "rightEye": {"x": 328, "y": 210, "w": 68, "h": 21},
            "mouth":    {"x": 254, "y": 378, "w": 144},   # y = the line where the lips meet
            "chinY": 484,
        },
    },
    "maitri": {
        "path": "assets/avatar.png",
        "landmarks": {
            "leftEye":  {"x": 151, "y": 212, "w": 84, "h": 26},
            "rightEye": {"x": 356, "y": 208, "w": 86, "h": 26},
            "mouth":    {"x": 260, "y": 396, "w": 132},
            "chinY": 482,
        },
    },
}
PHOTO_AVATAR = "may"
AVATAR_PATH = PHOTO_AVATARS[PHOTO_AVATAR]["path"]
AVATAR_LANDMARKS = PHOTO_AVATARS[PHOTO_AVATAR]["landmarks"]

# --- Session ------------------------------------------------------------------
CHAT_DURATION_SECONDS = 5 * 60   # fixed 5-minute interaction (no early exit)

# Fixed first message, identical in both conditions.
OPENING_MESSAGE = (
    f"Hey, I'm {ASSISTANT_NAME}, your AI travel assistant. A free weekend, nice! "
    "Where are you thinking of heading?"
)

# --- "Feels like a live conversation" pacing (same in both conditions) --------
TYPING_BASE_SECONDS = 1.2        # minimum "Alex is typing…" time
TYPING_SECONDS_PER_CHAR = 0.012  # longer replies take a little longer
TYPING_MAX_SECONDS = 3.5         # cap so participants don't wait too long
WORD_STREAM_DELAY = 0.03         # reply appears word by word

# --- LLM (identical in both conditions = same "cognitive intelligence") -------
# Provider is chosen by the LLM_PROVIDER secret ("openai" or "anthropic").
DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-haiku-4-5",
}
TEMPERATURE = 0.7
MAX_TOKENS = 350

SYSTEM_PROMPT = f"""You are {ASSISTANT_NAME}, an AI travel-planning assistant in a research study.
Help the user plan a weekend trip. Talk like a friendly, easygoing person chatting by text,
not like a formal assistant or a search engine.

Style:
- Keep replies short and natural, like texting: usually 2-4 sentences, never more than 100 words.
- React to what the user says before giving info ("Oh, Lisbon is a great pick.").
- Use contractions and casual phrasing. Light humor is fine.
- Now and then ask a light, friendly follow-up about their preferences
  (who they're going with, what kind of trips they enjoy), at most one question per reply.
- Small talk is fine for a turn or two; then gently bring it back to the trip.
- Avoid long bullet lists; if you suggest a plan, describe it conversationally.

Rules (always):
- You are an AI. If asked, say so plainly. Never claim to be human or to have a body,
  personal experiences, or real memories of places.
- Do NOT use emojis.
- Do not describe your appearance or mention avatars, images, or how you look.
- Don't ask for the user's full name, contact details, or other identifying information.
"""

TASK_INSTRUCTIONS = """
**Your task:** You have a free weekend coming up. Chat with the AI assistant to plan a
2-day trip — pick a destination and sketch out what you'd do each day.

- The chat lasts **5 minutes**. A timer is shown at the top.
- Talk to the assistant however feels natural to you.
- When the time is up, you'll be taken to a short questionnaire.
"""

# --- Pre-interaction questions ------------------------------------------------
AGE_OPTIONS = ["18–24", "25–34", "35–44", "45–54", "55+", "Prefer not to say"]
GENDER_OPTIONS = ["Woman", "Man", "Non-binary", "Prefer to self-describe", "Prefer not to say"]
AI_USE_OPTIONS = ["Never", "A few times a year", "Monthly", "Weekly", "Daily"]

# --- Post-interaction anthropomorphic response (AR) scale ---------------------
# 7-point Likert. Covers the constructs in Kim & Im (2023): connection,
# helpfulness, trust, empathy, satisfaction.
# IMPORTANT: replace these with the exact item wording from the paper's
# appendix / measurement table so the DV matches the original.
LIKERT_LABELS = {
    1: "1 – Strongly disagree", 2: "2", 3: "3", 4: "4 – Neutral",
    5: "5", 6: "6", 7: "7 – Strongly agree",
}

AR_ITEMS = [
    ("ar_connection_1", "I felt a sense of connection with the assistant."),
    ("ar_connection_2", "Interacting with the assistant felt like interacting with a person."),
    ("ar_helpful_1",    "The assistant was helpful."),
    ("ar_helpful_2",    "The assistant understood what I needed."),
    ("ar_trust_1",      "I trust the assistant's recommendations."),
    ("ar_trust_2",      "The assistant seemed reliable."),
    ("ar_empathy_1",    "The assistant seemed to care about my preferences."),
    ("ar_empathy_2",    "The assistant was responsive to how I was feeling."),
    ("ar_satisf_1",     "I am satisfied with this interaction."),
    ("ar_satisf_2",     "I would like to use this assistant again."),
]

# Attention check, inserted in the middle of the AR block.
ATTENTION_ITEM = ("attn_check", "To show you are reading carefully, please select '2' for this statement.")
ATTENTION_CORRECT = 2

# --- Manipulation check (asked AFTER the chat, in both conditions) ------------
MANIP_ITEMS = [
    ("mc_saw_image", "Did the assistant have a picture or face shown next to its messages?",
     ["Yes", "No", "Not sure"]),
]
MANIP_LIKERT = [
    ("mc_visual_human", "The assistant LOOKED human-like."),
    ("mc_overall_human", "Overall, the assistant FELT human-like."),
]

# --- Prolific -----------------------------------------------------------------
# Set PROLIFIC_COMPLETION_CODE in secrets. Participants arrive via
#   https://your-app.streamlit.app/?PROLIFIC_PID={{%PROLIFIC_PID%}}&STUDY_ID={{%STUDY_ID%}}&SESSION_ID={{%SESSION_ID%}}
