"""Avatar vs. no-avatar AI assistant experiment (replication of Kim & Im, 2023).

Flow: consent → background questions → task instructions → 5-min chat → survey → debrief
Run locally:  streamlit run app.py
Test a specific condition:  http://localhost:8501/?test=1&condition=avatar
"""

import os
import random
import time
import uuid
from datetime import datetime, timezone

import streamlit as st

import config
from llm import chat_completion
from storage import get_storage
from avatar_component import talking_avatar

# The chat page uses the full width for the side-by-side avatar panel and chat.
st.set_page_config(page_title="AI Assistant Study", page_icon="🧭",
                   layout="wide" if st.session_state.get("stage") == "chat" else "centered")


# ---------------------------------------------------------------- helpers ----
def secret(key, default=None):
    """Read from Streamlit secrets, then environment variables."""
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass  # no secrets.toml at all
    return os.environ.get(key, default)


def all_secrets():
    try:
        return st.secrets
    except Exception:
        return {}


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@st.cache_resource
def storage():
    return get_storage(all_secrets())


def assign_condition(qp) -> str:
    """Balanced assignment: go to whichever condition has fewer people so far
    (ties broken randomly). In test mode, ?condition=... forces a condition."""
    if qp.get("test") == "1" and qp.get("condition") in config.CONDITIONS:
        return qp["condition"]
    counts = storage().count_assignments()
    fewest = min(counts.values())
    return random.choice([c for c, n in counts.items() if n == fewest])


def assistant_avatar() -> str:
    s = st.session_state
    # small picture next to Alex's chat messages
    return config.CHAT_AVATAR_PATH if s.condition == "avatar" else config.NO_AVATAR_ICON


def log_message(role, content):
    s = st.session_state
    s.turn += 1
    storage().log_message({
        "participant_id": s.pid,
        "condition": s.condition,
        "turn": s.turn,
        "role": role,
        "content": content,
        "timestamp": now_iso(),
        "seconds_since_start": round(time.time() - s.chat_start_ts, 1) if s.chat_start_ts else "",
    })


def go(stage):
    st.session_state.stage = stage
    st.rerun()


def likert(key, text, label_map=None):
    label_map = label_map or config.LIKERT_LABELS
    return st.radio(text, options=list(label_map), format_func=lambda v: label_map[v],
                    horizontal=True, index=None, key=key)


# ------------------------------------------------------------ session init ----
qp = st.query_params
s = st.session_state
if "stage" not in s:
    s.stage = "consent"
    s.pid = ("TEST-" if qp.get("test") == "1" else "") + uuid.uuid4().hex[:10]
    s.prolific_pid = qp.get("PROLIFIC_PID", "")
    s.study_id = qp.get("STUDY_ID", "")
    s.session_id = qp.get("SESSION_ID", "")
    s.condition = None
    s.messages = []          # [{"role", "content"}] shown in the chat
    s.turn = 0
    s.chat_start_ts = None
    s.record = {}            # everything that goes into the participants table


# ================================================================= STAGES =====

# --- 1. Consent ---------------------------------------------------------------
if s.stage == "consent":
    st.title("AI Assistant Study")
    st.markdown("""
In this study you'll chat with an AI assistant for **5 minutes** to plan a short trip,
then answer a short questionnaire. The whole study takes about **10 minutes**.

- Your chat messages and answers will be recorded and analyzed for a Cornell Tech class project.
- **Do not share personal identifying information** (full name, address, phone) in the chat.
- Data are stored without your name and reported only in aggregate.
- Participation is voluntary and you may stop at any time by closing this page.
- Please **don't refresh the page** during the study — your progress would be lost.

Questions? Contact the researchers: mm3635@cornell.edu, hh867@cornell.edu
""")
    agree = st.checkbox("I am 18 or older, I have read the information above, and I agree to take part.")
    if st.button("Continue", type="primary", disabled=not agree):
        s.condition = assign_condition(qp)
        s.record["consent_at"] = now_iso()
        storage().log_assignment({
            "participant_id": s.pid, "condition": s.condition, "assigned_at": now_iso(),
            "prolific_pid": s.prolific_pid, "study_id": s.study_id, "session_id": s.session_id,
        })
        go("background")

# --- 2. Background questions -------------------------------------------------
elif s.stage == "background":
    st.title("A few questions about you")
    with st.form("background"):
        age = st.selectbox("Age", config.AGE_OPTIONS, index=None, placeholder="Select…")
        gender = st.selectbox("Gender", config.GENDER_OPTIONS, index=None, placeholder="Select…")
        ai_use = st.radio("How often do you use AI chatbots (e.g., ChatGPT, Claude, Gemini)?",
                          config.AI_USE_OPTIONS, index=None, horizontal=True)
        submitted = st.form_submit_button("Continue", type="primary")
    if submitted:
        if None in (age, gender, ai_use):
            st.error("Please answer all questions.")
        else:
            s.record.update(age=age, gender=gender, ai_use_freq=ai_use)
            go("instructions")

# --- 3. Instructions ----------------------------------------------------------
elif s.stage == "instructions":
    st.title("Your task")
    st.markdown(config.TASK_INSTRUCTIONS)
    if config.VOICE_ON:
        st.info("🔊 Alex will talk out loud, so please turn your sound on.")
    if st.button("Go to the chat", type="primary"):
        s.messages = [{"role": "assistant", "content": config.OPENING_MESSAGE}]
        go("chat")

# --- 4. Chat ------------------------------------------------------------------
elif s.stage == "chat":
    # Clear message if the API key is missing, instead of a confusing failure later
    if not secret("LLM_API_KEY"):
        st.error("No API key found. Create `.streamlit/secrets.toml` in the project folder with "
                 "`LLM_PROVIDER` and `LLM_API_KEY` (see README), then restart the app.")
        st.stop()
    left, right = st.columns([2, 3], gap="medium")

    # Avatar panel (left). Same panel, voice and sound bars in both conditions;
    # only the "avatar" condition shows the animated face.
    with left:
        n_assistant = sum(m["role"] == "assistant" for m in s.messages)
        last_reply = next((m["content"] for m in reversed(s.messages) if m["role"] == "assistant"), "")
        panel_state = talking_avatar(
            mode="avatar" if s.condition == "avatar" else "none",
            image_path=config.AVATAR_PATH,
            landmarks=config.AVATAR_LANDMARKS,
            speak_id=n_assistant,
            speak_text=last_reply,
            voice_on=config.VOICE_ON,
            voices=config.VOICE_PREFERENCES,
            height=config.PANEL_HEIGHT,
            style=config.AVATAR_STYLE,
            colors=config.CHARACTER_COLORS,
            debug=qp.get("test") == "1" and qp.get("landmarks") == "1",
            key="avatar_panel",
        )

    # The 5-minute clock starts when the participant clicks "Start conversation"
    started = bool(panel_state and panel_state.get("ready")) or s.chat_start_ts is not None
    if started and s.chat_start_ts is None:
        s.chat_start_ts = time.time()
        s.record["chat_started_at"] = now_iso()
        log_message("assistant", config.OPENING_MESSAGE)

    time_up = started and (time.time() - s.chat_start_ts) >= config.CHAT_DURATION_SECONDS

    with right:
        @st.fragment(run_every=1)
        def countdown():
            if s.chat_start_ts is None:
                st.progress(1.0, text="Click **Start conversation** on the left to begin")
                return
            rem = config.CHAT_DURATION_SECONDS - (time.time() - s.chat_start_ts)
            if rem <= 0:
                if not s.get("time_up_shown"):
                    s.time_up_shown = True
                    st.rerun()  # full rerun to lock the chat
                st.info("⏱️ Time's up! Please continue to the questionnaire.")
            else:
                m, sec = divmod(int(rem), 60)
                st.progress(rem / config.CHAT_DURATION_SECONDS, text=f"Time remaining: {m}:{sec:02d}")

        countdown()
        st.subheader(f"Chat with {config.ASSISTANT_NAME}")
        box = st.container(height=config.CHAT_BOX_HEIGHT)
        with box:
            if started:
                for msg in s.messages:
                    avatar = assistant_avatar() if msg["role"] == "assistant" else None
                    with st.chat_message(msg["role"], avatar=avatar):
                        st.markdown(msg["content"])

        if time_up and st.button("Continue to questionnaire", type="primary"):
            s.record["chat_ended_at"] = now_iso()
            go("survey")

    if not time_up:
        prompt = st.chat_input("Type your message…", disabled=not started)
        if prompt:
            s.messages.append({"role": "user", "content": prompt})
            log_message("user", prompt)
            with box:
                with st.chat_message("user"):
                    st.markdown(prompt)
                with st.chat_message("assistant", avatar=assistant_avatar()):
                    # "Alex is typing…" indicator, identical in both conditions
                    typing = st.empty()
                    typing.markdown(f"*{config.ASSISTANT_NAME} is typing…*")
                    t0 = time.time()
                    try:
                        provider = secret("LLM_PROVIDER", "openai")
                        reply = chat_completion(
                            provider=provider,
                            api_key=secret("LLM_API_KEY"),
                            model=secret("LLM_MODEL") or config.DEFAULT_MODELS[provider],
                            history=s.messages,
                        )
                        role_logged = "assistant"
                    except Exception as e:
                        print(f"LLM error for {s.pid}: {e!r}")
                        reply = "Sorry, I had trouble responding just now. Could you say that again?"
                        role_logged = "assistant_error"

                    # Human-paced reply: wait a bit longer for longer replies (capped),
                    # minus the time the API call already took, then type word by word.
                    target = min(config.TYPING_BASE_SECONDS + len(reply) * config.TYPING_SECONDS_PER_CHAR,
                                 config.TYPING_MAX_SECONDS)
                    remaining_wait = target - (time.time() - t0)
                    if remaining_wait > 0:
                        time.sleep(remaining_wait)
                    typing.empty()

                    def word_stream(text):
                        for word in text.split(" "):
                            yield word + " "
                            time.sleep(config.WORD_STREAM_DELAY)

                    st.write_stream(word_stream(reply))
            s.messages.append({"role": "assistant", "content": reply})
            log_message(role_logged, reply)
            st.rerun()  # the avatar panel then speaks the new reply

# --- 5. Survey ----------------------------------------------------------------
elif s.stage == "survey":
    st.title("About the assistant")
    st.caption(f"Think about your conversation with {config.ASSISTANT_NAME}. "
               "How much do you agree with each statement?")

    items = list(config.AR_ITEMS)
    items.insert(5, config.ATTENTION_ITEM)

    with st.form("survey"):
        answers = {}
        for key, text in items:
            answers[key] = likert(key, f"**{text}**")
            st.divider()

        st.markdown("#### A few final questions")
        for key, text, opts in config.MANIP_ITEMS:
            answers[key] = st.radio(text, opts, index=None, horizontal=True, key=key)
        for key, text in config.MANIP_LIKERT:
            answers[key] = likert(key, text)
        feedback = st.text_area("Anything else you'd like to tell us? (optional)")
        submitted = st.form_submit_button("Submit", type="primary")

    if submitted:
        if any(v is None for v in answers.values()):
            st.error("Please answer every question (only the last box is optional).")
        else:
            ar_vals = [answers[k] for k, _ in config.AR_ITEMS]
            s.record.update(answers)
            s.record.update(
                participant_id=s.pid, condition=s.condition,
                prolific_pid=s.prolific_pid, study_id=s.study_id, session_id=s.session_id,
                completed_at=now_iso(),
                n_user_messages=sum(m["role"] == "user" for m in s.messages),
                attn_passed=int(answers[config.ATTENTION_ITEM[0]] == config.ATTENTION_CORRECT),
                ar_mean=round(sum(ar_vals) / len(ar_vals), 3),
                open_feedback=feedback,
            )
            storage().log_participant(s.record)
            go("done")

# --- 6. Debrief ---------------------------------------------------------------
elif s.stage == "done":
    st.title("Thank you!")
    st.markdown(f"""
Your responses have been recorded.

**About this study:** we are studying whether giving an AI assistant a visual appearance
(a face/avatar) changes how human-like people find it. Participants were randomly shown
the assistant either with or without an avatar; everything else, including the AI model
and its instructions, was identical. Please don't discuss the study with others who may take part.
""")
    code = secret("PROLIFIC_COMPLETION_CODE")
    if s.prolific_pid and code:
        st.success(f"Your Prolific completion code is **{code}**")
        st.link_button("Return to Prolific",
                       f"https://app.prolific.com/submissions/complete?cc={code}", type="primary")
    else:
        st.info("You can now close this page.")
