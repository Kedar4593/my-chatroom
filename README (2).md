# 💬 ChatNow — Multi-User Real-Time Chatroom

A visually polished multi-user chatroom built with **Streamlit**, inspired by Instagram DMs.  
All users in the same room see each other's messages in near real-time (3-second auto-refresh).

---

## ✨ Features

| Feature | Detail |
|---|---|
| **Multi-user** | Messages stored in `data/chatroom.json` — shared across all browser sessions |
| **5 rooms** | General, Tech Talk, Gaming, Music, Random |
| **Online presence** | Members shown with green dot; auto-expires after 90s of inactivity |
| **IG-style bubbles** | Your messages right-aligned (gradient); others left-aligned (glass) |
| **Unique colors** | Each username gets a deterministic gradient (consistent across sessions) |
| **Auto-refresh** | Page reloads every 3 s when joined — no manual refresh needed |
| **Timestamps + dates** | Every message shows time; date dividers appear on day change |
| **Avatar strip** | Online members shown as stacked avatars at the top of chat |

---

## 🚀 Run Locally

```bash
git clone https://github.com/YOUR_USERNAME/chatnow.git
cd chatnow
pip install -r requirements.txt
streamlit run app.py
```

Open **http://localhost:8501** in **two different browser tabs** to test multi-user chat.

---

## ☁️ Deploy on Streamlit Cloud

1. Push this repo to GitHub (all 3 files: `app.py`, `requirements.txt`, `.gitignore`)
2. Go to **[share.streamlit.io](https://share.streamlit.io)** → Sign in with GitHub
3. Click **New app** → select your repo, branch `main`, main file `app.py`
4. Click **Deploy** — done in ~60 seconds!

> **Note:** Streamlit Cloud has an ephemeral filesystem — `data/chatroom.json` resets on  
> every redeploy/restart. For persistent production storage, swap the JSON layer for  
> **Supabase**, **Firebase**, or **TinyDB** (happy to help upgrade!).

---

## 📁 Project Structure

```
chatnow/
├── app.py            # All logic + UI in one file
├── requirements.txt  # streamlit only
├── .gitignore        # excludes data/ folder
└── data/             # auto-created at runtime
    └── chatroom.json # shared message store
```

---

## 🎨 Design Notes

- **Palette**: deep-space dark (#0d0d1a) with Instagram-gradient accents
- **Font**: Inter (via Google Fonts)
- **Bubbles**: linear-gradient on own messages; frosted-glass on others
- **Presence**: heartbeat written to JSON every 15 s; members expire after 90 s
