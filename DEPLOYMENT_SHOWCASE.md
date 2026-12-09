# Public showcase + web chat deployment

## What this adds

- Public project website: frontend/public/index.html
- Browser chat: frontend/public/chat.html, reusing the existing FastAPI query pipeline
- Persistent demo conversations and demo tickets in a separate SQLite file: backend/web_chat.db (ignored by Git)
- Admin transcript viewer: frontend/public/admin-conversations.html
- Shared admin API key for every /admin/* endpoint
- Separate internal key for the legacy /query endpoint used by Twilio

The public chat rejects 8-digit registration numbers. Use synthetic/general queries only in an interview demo. Do not expose real student records.

## 1. Local setup

Configure the existing college database and knowledge base, install the project's backend dependencies, and start Ollama with the model configured in backend/main.py.

Create a local .env file (never commit it):

    ADMIN_API_KEY=replace-with-a-long-random-secret
    INTERNAL_QUERY_KEY=another-long-random-secret
    FRONTEND_ORIGINS=http://127.0.0.1:5500,http://localhost:5500

Use different random values for both keys. Generate each with Python:

    python -c "import secrets; print(secrets.token_urlsafe(40))"

Start the API from the repository root using the command you already use, for example:

    uvicorn backend.main:app --host 127.0.0.1 --port 8000

Serve frontend/public with a static server (for example VS Code Live Server). Open index.html, then choose Try Me.

The old ticket dashboard remains in frontend/index.html; it now asks for ADMIN_API_KEY before loading protected admin data.

## 2. Public deployment with Cloudflare Pages + local Ollama

Recommended zero-hosting-cost interview setup:

1. Create a Cloudflare Pages project connected to this GitHub repository.
2. Set the Pages root directory to frontend/public. The landing page will be the site's root.
3. Deploy the static website.
4. Run FastAPI and Ollama on your laptop during the interview.
5. Expose FastAPI using a Cloudflare Tunnel. Do not expose Ollama port 11434 directly.
6. Edit frontend/public/config.js and set window.HELPLINE_API_BASE to the HTTPS tunnel URL.
7. Set FRONTEND_ORIGINS on the backend to the exact Pages origin, e.g. https://your-project.pages.dev.
8. Set ADMIN_API_KEY and INTERNAL_QUERY_KEY in the backend environment.
9. Redeploy the static site after changing config.js.

A Quick Tunnel URL can change. For repeated interviews, use a named tunnel and a stable hostname if you own a domain. The laptop, Ollama, FastAPI and tunnel must remain running during the demo. The website itself can stay hosted while the AI backend is offline.

## 3. Admin transcript review

Open /admin-conversations.html on the Pages site and enter ADMIN_API_KEY. The viewer lists conversations, message counts and demo tickets. The old ticket dashboard is separate and remains in frontend/index.html in the repository.

The admin key is a shared MVP secret, not a full user/role authentication system. Use it only for a controlled interview demo. For production, replace it with proper admin login, hashed credentials, sessions, role-based authorization, rate limiting and audit logs.

## 4. Architecture

    Public Pages website
      ├── Project story / architecture / roadmap
      └── Try Me → Web chat
                     │ HTTPS
                     ▼
                 FastAPI /web-chat
                     ├── Input Guard
                     ├── Topic Guard + intent detection
                     ├── RAG / ChromaDB
                     ├── Student DB access (not exposed by public demo)
                     ├── Ollama local model
                     ├── Output Guard
                     └── Demo conversation + ticket storage
                             │
                             ▼
                     Admin transcript viewer

    Phone channel: Twilio → voice handlers → authenticated internal /query

## 5. Editing the front page

Edit frontend/public/index.html:

- The Maker's Note: replace the three bracketed prompts with your real inspiration, challenges and lessons.
- Development Journey: replace the five timeline prompts with what you actually built and when.
- Problem section: add the specific problem you observed and the people affected.
- Roadmap: remove features you do not intend to build and add your own next steps.

The landing page is plain HTML so you can edit it without learning a frontend framework. Keep claims accurate: distinguish implemented features from planned features.

## 6. Important current limitations

- Web demo conversations are stored in a separate SQLite database on the backend machine. Back it up if you need to retain interview transcripts.
- The public chat is for synthetic/general college queries only and blocks 8-digit registration numbers.
- The admin API key is a shared MVP gate; it is not production-grade authentication.
- Existing student data/database code in the current main branch is SQLite. Do not describe this branch as PostgreSQL unless the PostgreSQL implementation is merged.
- The public page is static. AI replies require the backend, local model and tunnel to be running.
- Before public/real-student use, add rate limits, retention/deletion controls, proper authentication, privacy notice and deployment monitoring.
