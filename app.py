"""
╔══════════════════════════════════════════════╗
║   ChatNow — Multi-user Real-Time Chatroom    ║
║   Backend : Streamlit + JSON file store      ║
║   Deploy  : Streamlit Cloud (single file)    ║
╚══════════════════════════════════════════════╝

HOW MULTI-USER WORKS
────────────────────
Streamlit re-runs the script on every user interaction.
We persist all messages + members to  data/chatroom.json
so every browser session reads the same shared state.
Auto-refresh (st.rerun via a JS interval) pulls new msgs
every 3 seconds — giving a near-real-time feel.
"""

import streamlit as st
import json, os, time, hashlib, random
from datetime import datetime
from pathlib import Path

# ── Constants ────────────────────────────────────────────────────────────────
DATA_DIR  = Path("data")
DATA_FILE = DATA_DIR / "chatroom.json"
MAX_MSGS  = 200          # cap stored messages per room
POLL_MS   = 3000         # JS auto-refresh interval (ms)

ROOMS = [
    {"id": "general",  "name": "General",    "emoji": "🌐", "desc": "Say anything"},
    {"id": "tech",     "name": "Tech Talk",  "emoji": "💻", "desc": "Geek out together"},
    {"id": "gaming",   "name": "Gaming",     "emoji": "🎮", "desc": "GG no re"},
    {"id": "music",    "name": "Music",      "emoji": "🎵", "desc": "Vibes only"},
    {"id": "random",   "name": "Random",     "emoji": "🎲", "desc": "Anything goes"},
]
ROOM_IDS = {r["id"]: r for r in ROOMS}

# 10 distinct gradient pairs (bg_from, bg_to, text)
PALETTES = [
    ("#833ab4", "#fd1d1d"),   # instagram classic
    ("#0ea5e9", "#6366f1"),   # sky-indigo
    ("#10b981", "#0ea5e9"),   # emerald-sky
    ("#f59e0b", "#ef4444"),   # amber-rose
    ("#ec4899", "#8b5cf6"),   # pink-violet
    ("#14b8a6", "#6366f1"),   # teal-indigo
    ("#f97316", "#ec4899"),   # orange-pink
    ("#6366f1", "#06b6d4"),   # indigo-cyan
    ("#84cc16", "#0ea5e9"),   # lime-sky
    ("#a855f7", "#ec4899"),   # purple-pink
]

# ── Data layer ───────────────────────────────────────────────────────────────

def _init_store() -> dict:
    return {r["id"]: {"messages": [], "members": {}} for r in ROOMS}


def load_store() -> dict:
    DATA_DIR.mkdir(exist_ok=True)
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text())
        except Exception:
            pass
    store = _init_store()
    DATA_FILE.write_text(json.dumps(store))
    return store


def save_store(store: dict):
    DATA_DIR.mkdir(exist_ok=True)
    DATA_FILE.write_text(json.dumps(store, ensure_ascii=False))


def post_message(room_id: str, username: str, text: str, kind: str = "chat"):
    store = load_store()
    if room_id not in store:
        store[room_id] = {"messages": [], "members": {}}
    msgs = store[room_id]["messages"]
    msgs.append({
        "id":   f"{time.time_ns()}",
        "user": username,
        "text": text,
        "kind": kind,          # "chat" | "join" | "leave"
        "ts":   datetime.now().strftime("%H:%M"),
        "date": datetime.now().strftime("%d %b"),
    })
    store[room_id]["messages"] = msgs[-MAX_MSGS:]
    save_store(store)


def set_member(room_id: str, username: str, active: bool):
    store = load_store()
    if room_id not in store:
        store[room_id] = {"messages": [], "members": {}}
    if active:
        store[room_id]["members"][username] = time.time()
    else:
        store[room_id]["members"].pop(username, None)
    save_store(store)


def get_active_members(room_id: str, store: dict) -> list[str]:
    """Members seen in the last 90 seconds are 'online'."""
    members = store.get(room_id, {}).get("members", {})
    cutoff  = time.time() - 90
    return sorted(u for u, t in members.items() if t > cutoff)


# ── Visual helpers ────────────────────────────────────────────────────────────

def palette_for(username: str) -> tuple[str, str]:
    idx = int(hashlib.md5(username.encode()).hexdigest(), 16) % len(PALETTES)
    return PALETTES[idx]


def avatar_html(username: str, size: int = 38, ring: bool = False) -> str:
    g_from, g_to = palette_for(username)
    ring_style = (
        f"outline:2px solid {g_from}; outline-offset:2px;"
        if ring else ""
    )
    return (
        f'<div style="width:{size}px;height:{size}px;border-radius:50%;'
        f'background:linear-gradient(135deg,{g_from},{g_to});'
        f'display:flex;align-items:center;justify-content:center;'
        f'font-size:{size//2.6:.0f}px;font-weight:700;color:#fff;'
        f'flex-shrink:0;{ring_style}">'
        f'{username[0].upper()}</div>'
    )


def bubble_html(msg: dict, is_own: bool) -> str:
    user  = msg["user"]
    text  = msg["text"]
    ts    = msg["ts"]
    g_from, g_to = palette_for(user)

    if is_own:
        bubble_style = (
            f"background:linear-gradient(135deg,{g_from},{g_to});"
            "color:#fff;border-radius:18px 18px 4px 18px;"
        )
        row_style   = "flex-direction:row-reverse;"
        name_style  = "display:none;"
        ts_style    = "color:rgba(255,255,255,0.55);text-align:right;"
        wrap_align  = "align-items:flex-end;"
    else:
        bubble_style = (
            "background:rgba(255,255,255,0.08);"
            "color:#f0f0f0;border-radius:18px 18px 18px 4px;"
            "border:1px solid rgba(255,255,255,0.1);"
        )
        row_style   = ""
        name_style  = f"color:{g_from};font-size:0.72rem;font-weight:600;margin-bottom:3px;"
        ts_style    = "color:rgba(255,255,255,0.35);"
        wrap_align  = "align-items:flex-start;"

    av = avatar_html(user, 34)

    return f"""
<div style="display:flex;gap:10px;margin-bottom:12px;{row_style}align-items:flex-end;">
  {av}
  <div style="display:flex;flex-direction:column;max-width:68%;{wrap_align}">
    <span style="{name_style}">{'' if is_own else user}</span>
    <div style="padding:10px 14px;font-size:0.88rem;line-height:1.5;
                word-wrap:break-word;{bubble_style}">{text}</div>
    <span style="font-size:0.68rem;margin-top:3px;{ts_style}">{ts}</span>
  </div>
</div>"""


def system_html(text: str) -> str:
    return (
        f'<div style="text-align:center;color:rgba(255,255,255,0.3);'
        f'font-size:0.72rem;margin:8px 0;">{text}</div>'
    )


# ── CSS ───────────────────────────────────────────────────────────────────────
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html,body,[class*="css"]{font-family:'Inter',sans-serif;}

/* App background */
.stApp{
  background:linear-gradient(160deg,#0d0d1a 0%,#12122a 60%,#0d0d1a 100%);
  min-height:100vh;
}

/* Sidebar */
[data-testid="stSidebar"]{
  background:#0d0d1a!important;
  border-right:1px solid rgba(255,255,255,0.06)!important;
}
[data-testid="stSidebar"] *{color:#e2e8f0!important;}

/* Inputs */
.stTextInput input{
  background:rgba(255,255,255,0.05)!important;
  border:1.5px solid rgba(255,255,255,0.12)!important;
  border-radius:12px!important;
  color:#f8fafc!important;
  font-family:'Inter',sans-serif!important;
}
.stTextInput input:focus{
  border-color:#833ab4!important;
  box-shadow:0 0 0 3px rgba(131,58,180,0.2)!important;
}
.stTextInput input::placeholder{color:rgba(255,255,255,0.28)!important;}

/* Buttons */
.stButton>button{
  background:linear-gradient(135deg,#833ab4,#fd1d1d)!important;
  color:#fff!important;border:none!important;
  border-radius:12px!important;font-weight:600!important;
  font-family:'Inter',sans-serif!important;
  transition:opacity .15s,transform .15s!important;
}
.stButton>button:hover{
  opacity:.85!important;transform:translateY(-1px)!important;
  box-shadow:0 4px 18px rgba(131,58,180,0.5)!important;
}

/* Scrollbar */
::-webkit-scrollbar{width:4px;}
::-webkit-scrollbar-thumb{background:rgba(131,58,180,0.4);border-radius:10px;}
::-webkit-scrollbar-track{background:transparent;}

/* Hide Streamlit chrome */
#MainMenu,footer,[data-testid="stToolbar"]{visibility:hidden;}
</style>
"""

# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ChatNow",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(CSS, unsafe_allow_html=True)

# ── Session state defaults ────────────────────────────────────────────────────
def ss(key, default):
    if key not in st.session_state:
        st.session_state[key] = default

ss("username",     "")
ss("room_id",      "general")
ss("joined",       False)
ss("last_msg_id",  "")
ss("input_key",    0)
ss("last_hb",      0.0)   # last heartbeat time

# ── Heartbeat: keep member alive & auto-refresh ───────────────────────────────
now = time.time()
if st.session_state.joined and (now - st.session_state.last_hb) > 15:
    set_member(st.session_state.room_id, st.session_state.username, True)
    st.session_state.last_hb = now

# Auto-refresh JS (only while joined)
if st.session_state.joined:
    st.markdown(
        f"""<script>
        setTimeout(function(){{window.location.reload();}},{POLL_MS});
        </script>""",
        unsafe_allow_html=True,
    )

# ── Load shared store ─────────────────────────────────────────────────────────
store = load_store()

# ════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ════════════════════════════════════════════════════════════════════
with st.sidebar:
    # Logo / brand
    st.markdown("""
    <div style="padding:8px 0 18px;">
      <div style="font-size:1.5rem;font-weight:800;
                  background:linear-gradient(135deg,#833ab4,#fd1d1d);
                  -webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        💬 ChatNow
      </div>
      <div style="font-size:0.75rem;color:rgba(255,255,255,0.35);margin-top:2px;">
        Real-time · Open rooms
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Username ──
    st.markdown('<p style="font-size:0.78rem;font-weight:600;'
                'color:rgba(255,255,255,0.5);margin-bottom:4px;">YOUR NAME</p>',
                unsafe_allow_html=True)

    uname_input = st.text_input(
        "uname", value=st.session_state.username,
        placeholder="e.g. Kedar99", label_visibility="collapsed",
        disabled=st.session_state.joined,
    )
    if not st.session_state.joined:
        st.session_state.username = uname_input.strip()

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Room list ──
    st.markdown('<p style="font-size:0.78rem;font-weight:600;'
                'color:rgba(255,255,255,0.5);margin-bottom:8px;">ROOMS</p>',
                unsafe_allow_html=True)

    for room in ROOMS:
        rid      = room["id"]
        members  = get_active_members(rid, store)
        n        = len(members)
        selected = rid == st.session_state.room_id
        bg  = "rgba(131,58,180,0.22)" if selected else "rgba(255,255,255,0.04)"
        brd = "rgba(131,58,180,0.6)"  if selected else "rgba(255,255,255,0.06)"

        if st.button(
            f"{room['emoji']} **{room['name']}**  ·  {n} online",
            key=f"room_{rid}",
            use_container_width=True,
        ):
            if st.session_state.joined and rid != st.session_state.room_id:
                # leave old room
                old = st.session_state.room_id
                set_member(old, st.session_state.username, False)
                post_message(old, st.session_state.username,
                             f"{st.session_state.username} left the room.", "leave")
                # join new room
                st.session_state.room_id = rid
                set_member(rid, st.session_state.username, True)
                post_message(rid, st.session_state.username,
                             f"{st.session_state.username} joined 👋", "join")
                st.session_state.last_hb = time.time()
            elif not st.session_state.joined:
                st.session_state.room_id = rid
            st.rerun()

    st.markdown("---")

    # ── Join / Leave ──
    if not st.session_state.joined:
        if st.button("✅ Join Room", use_container_width=True):
            u = st.session_state.username
            if not u:
                st.warning("Enter a username first.")
            else:
                rid = st.session_state.room_id
                st.session_state.joined   = True
                st.session_state.last_hb  = time.time()
                set_member(rid, u, True)
                post_message(rid, u, f"{u} joined the room 👋", "join")
                st.rerun()
    else:
        u   = st.session_state.username
        rid = st.session_state.room_id
        g1, g2 = palette_for(u)
        st.markdown(
            f'<div style="display:flex;gap:10px;align-items:center;'
            f'background:rgba(255,255,255,0.05);border-radius:14px;padding:10px 12px;">'
            f'{avatar_html(u, 40, ring=True)}'
            f'<div><div style="font-weight:600;font-size:0.9rem;">{u}</div>'
            f'<div style="font-size:0.72rem;color:#10b981;">● Online</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🚪 Leave Room", use_container_width=True):
            set_member(rid, u, False)
            post_message(rid, u, f"{u} left the room.", "leave")
            st.session_state.joined  = False
            st.session_state.last_hb = 0.0
            st.rerun()

    # ── Online members ──
    if st.session_state.joined:
        st.markdown("---")
        rid     = st.session_state.room_id
        members = get_active_members(rid, store)
        st.markdown(
            f'<p style="font-size:0.78rem;font-weight:600;'
            f'color:rgba(255,255,255,0.5);margin-bottom:8px;">'
            f'ONLINE · {len(members)}</p>',
            unsafe_allow_html=True,
        )
        for m in members:
            g1, _ = palette_for(m)
            st.markdown(
                f'<div style="display:flex;align-items:center;gap:8px;'
                f'margin-bottom:6px;">'
                f'{avatar_html(m, 28)}'
                f'<span style="font-size:0.82rem;">{m}</span>'
                f'<span style="margin-left:auto;width:7px;height:7px;'
                f'border-radius:50%;background:#10b981;'
                f'box-shadow:0 0 5px #10b981;"></span>'
                f'</div>',
                unsafe_allow_html=True,
            )


# ════════════════════════════════════════════════════════════════════
#  MAIN CHAT AREA
# ════════════════════════════════════════════════════════════════════
rid   = st.session_state.room_id
room  = ROOM_IDS[rid]
msgs  = store.get(rid, {}).get("messages", [])
online_members = get_active_members(rid, store)

# ── Header ────────────────────────────────────────────────────────
col_title, col_meta = st.columns([3, 1])
with col_title:
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:12px;'
        f'padding:10px 0 4px;">'
        f'<div style="font-size:2rem;">{room["emoji"]}</div>'
        f'<div>'
        f'<div style="font-size:1.25rem;font-weight:700;color:#f8fafc;">'
        f'{room["name"]}</div>'
        f'<div style="font-size:0.75rem;color:rgba(255,255,255,0.4);">'
        f'{room["desc"]}</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )
with col_meta:
    st.markdown(
        f'<div style="text-align:right;padding-top:14px;">'
        f'<span style="background:rgba(16,185,129,0.15);border:1px solid rgba(16,185,129,0.3);'
        f'border-radius:20px;padding:4px 12px;font-size:0.75rem;color:#10b981;">'
        f'● {len(online_members)} online</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

# thin gradient rule
st.markdown(
    '<div style="height:2px;background:linear-gradient(90deg,'
    '#833ab4 0%,#fd1d1d 50%,transparent 100%);'
    'border-radius:2px;margin-bottom:16px;"></div>',
    unsafe_allow_html=True,
)

# ── Online avatars strip ──────────────────────────────────────────
if online_members:
    avatars = "".join(
        f'<div style="margin-right:-8px;" title="{m}">{avatar_html(m,36,ring=True)}</div>'
        for m in online_members[:12]
    )
    extra = f"+{len(online_members)-12}" if len(online_members) > 12 else ""
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:4px;'
        f'background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.07);'
        f'border-radius:14px;padding:10px 14px;margin-bottom:14px;">'
        f'<div style="display:flex;">{avatars}</div>'
        f'<span style="margin-left:18px;font-size:0.78rem;color:rgba(255,255,255,0.45);">'
        f'{extra}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

# ── Message feed ─────────────────────────────────────────────────
feed_html = ""
prev_date = ""
for msg in msgs:
    if msg.get("date") != prev_date:
        feed_html += system_html(msg.get("date", ""))
        prev_date = msg.get("date", "")

    if msg["kind"] in ("join", "leave"):
        feed_html += system_html(msg["text"])
    else:
        is_own = (msg["user"] == st.session_state.username)
        feed_html += bubble_html(msg, is_own)

# Scroll-to-bottom trick: anchor at end
feed_html += '<div id="bottom"></div>'

st.markdown(
    f'<div style="background:rgba(255,255,255,0.03);'
    f'border:1px solid rgba(255,255,255,0.07);'
    f'border-radius:18px;padding:20px 16px;'
    f'height:420px;overflow-y:auto;margin-bottom:14px;">'
    f'{feed_html if feed_html.strip() else system_html("No messages yet — say hello! 👋")}'
    f'</div>'
    f'<script>'
    f'var el=document.getElementById("bottom");'
    f'if(el)el.scrollIntoView({{behavior:"instant"}});'
    f'</script>',
    unsafe_allow_html=True,
)

# ── Input bar ────────────────────────────────────────────────────
if st.session_state.joined:
    col_in, col_send = st.columns([9, 1])
    with col_in:
        txt = st.text_input(
            "msg",
            key=f"msg_{st.session_state.input_key}",
            placeholder=f"Message #{room['name'].lower()}…",
            label_visibility="collapsed",
        )
    with col_send:
        send = st.button("➤", use_container_width=True)

    if send and txt.strip():
        post_message(rid, st.session_state.username, txt.strip(), "chat")
        set_member(rid, st.session_state.username, True)   # refresh heartbeat
        st.session_state.last_hb  = time.time()
        st.session_state.input_key += 1
        st.rerun()
else:
    st.markdown(
        '<div style="background:rgba(255,255,255,0.03);border:1px solid '
        'rgba(255,255,255,0.07);border-radius:14px;padding:14px;text-align:center;">'
        '<span style="color:rgba(255,255,255,0.3);font-size:0.88rem;">'
        '← Enter a username and click <b>Join Room</b> to chat</span>'
        '</div>',
        unsafe_allow_html=True,
    )
