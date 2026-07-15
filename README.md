# AI Media Studio

A full-stack web app that generates **images, video, and audio** from a text
prompt. Built to match the workflow: **Login → Dashboard → Enter Prompt →
Choose Media Type → AI API Call → Generate Media → Preview → Save to
History → Download**.

## Tech stack

- **Frontend:** HTML + Bootstrap 5, vanilla JavaScript (`fetch`)
- **Backend:** Flask (Python)
- **Database:** SQLite (via SQLAlchemy)
- **AI APIs:** Stability AI (image + video), ElevenLabs (audio) — pluggable,
  with a built-in mock/placeholder generator so the app runs and can be
  demoed with **zero API keys**.

## Project structure

```
ai-media-generator/
├── app.py                 # Application factory / entrypoint
├── config.py               # Config (env vars)
├── extensions.py            # db, login_manager, bcrypt singletons
├── models.py                # User, MediaItem models
├── wsgi.py                  # Production entrypoint (gunicorn)
├── ai_providers/
│   ├── __init__.py          # Provider factory (mock vs real, per media type)
│   ├── mock.py               # No-API placeholder generator
│   ├── stability.py          # Real image + video generation (Stability AI)
│   └── elevenlabs.py         # Real audio generation (ElevenLabs)
├── routes/
│   ├── auth.py               # register / login / logout
│   ├── main.py                # dashboard page
│   └── api.py                  # /api/generate, /api/history, /download/<id>
├── templates/                # Jinja2 templates (Bootstrap-based)
├── static/
│   ├── css/style.css
│   ├── js/app.js
│   └── generated/             # Per-user generated media files (created at runtime)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## How generation works (pluggable providers)

`ai_providers/__init__.py` picks the provider automatically:

- If `STABILITY_API_KEY` is set → real image/video generation via Stability AI.
- If `ELEVENLABS_API_KEY` is set → real audio (text-to-speech) via ElevenLabs.
- If a key is **not** set, the app falls back to `MockProvider`, which produces
  real, playable placeholder files (a labeled PNG, a short animated GIF as a
  video stand-in, and a short WAV tone) with no external calls. This lets you
  run and demo the entire pipeline before paying for/adding API keys.

Note on video: Stability's public video model (Stable Video Diffusion) is
**image-to-video**, not text-to-video. So "video" generation here first
generates a still image from your prompt, then animates that image — this is
the actual capability Stability currently exposes.

## Local setup

1. **Clone/unzip the project, then create a virtual environment:**
   ```bash
   cd ai-media-generator
   python3 -m venv .venv
   source .venv/bin/activate      # Windows: .venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env: set SECRET_KEY, and optionally STABILITY_API_KEY / ELEVENLABS_API_KEY
   ```
   Leaving the API keys blank is fine — the app will use the mock provider.

4. **Run the app:**
   ```bash
   python app.py
   ```
   Visit `http://localhost:5000`, create an account, and start generating.

   The SQLite database and `static/generated/` folders are created
   automatically on first run.

## Adding real AI generation

### Free options (good for initial testing)

These are enabled by default or need no paid account:

- **Pollinations.AI** (images) — already the default when `STABILITY_API_KEY`
  is unset. No signup, no key. Nothing to configure; it just works.
- **Replicate** (video, Stable Video Diffusion) — free trial credits on
  signup, then pay-as-you-go. Sign up at replicate.com, create an API token
  under Account → API tokens, and set `REPLICATE_API_TOKEN` in `.env`.
- **Coqui TTS** (audio, runs locally) — completely free, no key, but it's a
  heavy install (pulls in PyTorch) and runs on your own CPU/GPU instead of
  calling an API. To use it:
  ```bash
  pip install -r requirements-coqui.txt
  ```
  Then set `USE_COQUI_TTS=true` in `.env`. The first request downloads the
  model (one-time) and generation will be noticeably slower than a cloud API,
  especially on CPU.

### Paid/production options

1. **Stability AI** (images + video): sign up at platform.stability.ai, create
   an API key, and set `STABILITY_API_KEY` in `.env`.
2. **ElevenLabs** (audio): sign up at elevenlabs.io, create an API key, and
   set `ELEVENLABS_API_KEY` in `.env`. Optionally set `ELEVENLABS_VOICE_ID` to
   a specific voice from your ElevenLabs account (defaults to the public
   "Rachel" voice).

No code changes are needed for any of these — the app detects which keys/flags
are set and picks a provider automatically per media type, in this order:

| Media type | Priority order |
|---|---|
| Image | Stability AI → Pollinations.AI → mock |
| Video | Replicate → Stability AI → mock |
| Audio | ElevenLabs → Coqui TTS (if `USE_COQUI_TTS=true`) → mock |

## Deploying

### Option A: Docker (recommended)

```bash
cp .env.example .env   # fill in SECRET_KEY and any API keys
docker compose up --build -d
```
The app will be available on port 5000. `instance/` (the SQLite DB) and
`static/generated/` (generated media) are mounted as volumes so data persists
across container restarts.

### Option B: Any Python host (Render, Railway, Fly.io, a VPS, etc.)

- Start command: `gunicorn --bind 0.0.0.0:$PORT --workers 3 --timeout 180 wsgi:app`
- Set the environment variables from `.env.example` in your host's dashboard.
- Make sure `SECRET_KEY` is a long random string and `SESSION_COOKIE_SECURE=true`
  once you're serving over HTTPS.
- For anything beyond light traffic, swap SQLite for a managed Postgres
  database by setting `DATABASE_URL` (SQLAlchemy supports both out of the
  box), and put generated media in cloud storage (S3, etc.) instead of local
  disk, since local disk usually isn't persistent on these platforms.

## Security notes before going to production

- Change `SECRET_KEY` to a long random value (don't reuse the dev default).
- Set `SESSION_COOKIE_SECURE=true` once served over HTTPS.
- Consider adding rate limiting on `/api/generate` (e.g. Flask-Limiter) since
  each call can hit a paid third-party API.
- Consider adding CSRF protection (e.g. Flask-WTF) on the login/register forms
  if you expose this publicly.

## API reference (for the frontend, or your own client)

| Method | Route              | Auth required | Description                          |
|--------|--------------------|:--------------:|--------------------------------------|
| POST   | `/register`         | No              | Create an account                    |
| POST   | `/login`             | No              | Log in                               |
| GET    | `/logout`            | Yes             | Log out                              |
| POST   | `/api/generate`       | Yes             | Body: `{prompt, media_type}` → generates and saves media |
| GET    | `/api/history`         | Yes             | List the current user's generated media |
| DELETE | `/api/media/<id>`       | Yes             | Delete a media item                 |
| GET    | `/download/<id>`         | Yes             | Download a generated file as attachment |
"# AI-based-image-and-video-generator" 
