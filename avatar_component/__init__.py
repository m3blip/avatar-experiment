"""Streamlit wrapper for the animated talking-avatar panel (frontend/index.html).

The frontend is plain HTML/JS, so there's no npm build step. Streamlit serves the
folder and keeps the iframe alive between reruns (as long as `key` stays the same),
which is what lets the voice keep working after the participant's first click.
"""

import base64
import os

import streamlit as st
import streamlit.components.v1 as components

_FRONTEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend")
_component = components.declare_component("talking_avatar", path=_FRONTEND)


@st.cache_data
def image_data_url(path: str) -> str:
    """Read the avatar image once and turn it into a data URL the iframe can draw."""
    ext = os.path.splitext(path)[1].lower().lstrip(".") or "png"
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    with open(path, "rb") as f:
        return f"data:image/{mime};base64,{base64.b64encode(f.read()).decode()}"


def talking_avatar(*, mode: str, image_path: str, landmarks: dict, speak_id: int,
                   speak_text: str, voice_on: bool, voices: list, height: int,
                   style: str = "character", colors: dict | None = None,
                   debug: bool = False, key: str = "talking_avatar"):
    """Render the panel. Returns {"ready": True} after the participant clicks
    "Start conversation", otherwise None.

    mode: "avatar" shows the animated avatar; "none" shows the same panel with no face.
    style: "character" (animated drawn avatar) or "photo" (animated photo).
    speak_id / speak_text: bump speak_id whenever there's a new assistant message.
    """
    return _component(
        mode=mode,
        style=style,
        colors=colors or {},
        image=image_data_url(image_path) if mode == "avatar" and style == "photo" else None,
        landmarks=landmarks,
        speak_id=speak_id,
        speak_text=speak_text,
        voice_on=voice_on,
        voices=voices,
        height=height,
        debug=debug,
        key=key,
        default=None,
    )
