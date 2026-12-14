# Lauki Voice Support

A voice-first customer support experience for Lauki. Customers can speak with the assistant about the included plan, billing, and network coverage PDFs. The agent cites those documents internally and avoids inventing prices or coverage details.

## Live demo

- **Voice support:** [lauki-voice-agent.onrender.com](https://lauki-voice-agent.onrender.com/)
- **Health check:** [/healthz](https://lauki-voice-agent.onrender.com/healthz)
- **Repository:** [avilash01/lauki-voice-support](https://github.com/avilash01/lauki-voice-support) (private)

## What is included

- A responsive support interface with microphone controls, connection state, elapsed call time, live transcript notes, and topic cards that remember the selected topic and personalize the next call.
- A small FastAPI service that serves the interface and issues short-lived, room-scoped LiveKit tokens. The API secret stays on the server.
- A LiveKit Agents worker that handles speech, tool use, and audio responses.
- Lightweight local document retrieval over docs/*.pdf; no Qdrant or Hugging Face model download is needed.
- Render Blueprint configuration and a GitHub Actions workflow for creating and deploying the LiveKit agent.
- Secret-safe defaults: .env, local databases, and model caches are excluded from Git.

The agent can answer only from the included documents for plan, billing, and coverage facts. It does not look up customer accounts, change service, or create support tickets.

## Free deployment layout

- **Render Free:** hosts the web interface and token API at one onrender.com address.
- **LiveKit Cloud Build:** hosts the real-time voice agent and media rooms.
- **GitHub Actions:** deploys the agent from the private GitHub repository.

The free services are suitable for a demo or light use. Render spins an idle web service down after 15 minutes and the next visit can take about a minute to wake. LiveKit Build may cold-start an idle agent, adding roughly 10–20 seconds to the first call. LiveKit Build currently includes 1,000 agent minutes and a hard-capped $2.50 of LiveKit Inference per month; calls stop working when an included limit is reached. See the official [Render free plan limits](https://render.com/docs/free) and [LiveKit quotas](https://docs.livekit.io/deploy/admin/quotas-and-limits/).

## Run locally

Use Python 3.11 or newer:

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
~~~

Fill in LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET in .env. Start the web app:

~~~powershell
uvicorn app:app --reload
~~~

Open http://localhost:8000. To start the agent locally for development, use a second terminal:

~~~powershell
python agent.py dev
~~~

python ingest.py reports how many searchable passages are available in the PDFs.

## Deploy to free hosting

### 1. Create a LiveKit Cloud project

Create a LiveKit Cloud project on the free **Build** plan. Copy its WebSocket URL, API key, and API secret. Do not put these values in source files.

### 2. Add GitHub Actions secrets

In the private GitHub repository, open **Settings → Secrets and variables → Actions** and add:

| Secret | Value |
| --- | --- |
| LIVEKIT_URL | Project WebSocket URL, such as wss://your-project.livekit.cloud |
| LIVEKIT_API_KEY | LiveKit project API key |
| LIVEKIT_API_SECRET | LiveKit project API secret |

This repository is already connected to its LiveKit project. Its `livekit.toml` binds the project to the existing hosted agent. Push changes to `agent.py`, `voiceagent/`, `requirements.txt`, `Dockerfile`, `.dockerignore`, or `docs/` to deploy an updated agent automatically. You can also run **Actions → LiveKit agent → Run workflow** and choose **deploy** for a manual deployment. Choose **create** only when setting up a new LiveKit project and agent; a new project has its own `livekit.toml` and agent ID.

### 3. Create the Render service

In Render, choose **New → Blueprint**, connect this repository, and select the render.yaml Blueprint. Choose the free instance when prompted. Set the same three LiveKit values in the Render environment form. Render then builds the FastAPI app and provides its public onrender.com URL.

If the Blueprint screen does not prompt for the values, open the created service's **Environment** page, add the three keys, and redeploy.

### 4. Confirm the app is ready

Open the Render URL. /healthz should return {"status":"ok"}. Start a call and allow microphone access. The first call after idle may take longer while the free service and agent wake up.

## Secrets and document handling

- Keep .env local. Only .env.example belongs in Git.
- Add the LiveKit keys to GitHub Actions and Render's secret environment settings; never paste them into a commit, issue, or chat.
- The PDFs are included in this private repository and are sent to LiveKit during the agent build so the worker can search them. Keep the GitHub repository private if those documents are not public.

