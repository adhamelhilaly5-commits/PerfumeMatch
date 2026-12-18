# PerfumeMatch Production Deployment

## Architecture

- Frontend: React/Vite on Vercel
- Backend: Flask/Gunicorn on Render
- Database and authentication data: Firebase Firestore
- Images: Cloudinary URLs
- Source control: GitHub, automatic deploy from `main`

## Render environment variables

Set these in the Render service dashboard:

| Variable | Purpose |
|---|---|
| `USE_FIREBASE` | Set to `1` for Firestore |
| `FIREBASE_CREDENTIALS_JSON` | Complete Firebase service-account JSON as one environment value |
| `FIRESTORE_COLLECTION` | Firestore perfume collection, normally `perfumes` |
| `FIRESTORE_CACHE_HOURS` | Local perfume cache lifetime |
| `SECRET_KEY` | Stable random signing key; Render can generate this |
| `ADMIN_EMAILS` | Comma-separated administrator emails |

Do not set or print `FIREBASE_CREDENTIALS_JSON` in source files or logs.

Render configuration: [render.yaml](render.yaml)

## Vercel configuration

The frontend root is `frontend`. Vercel should use:

- Framework preset: Vite
- Build command: `npm run build`
- Output directory: `dist`
- Install command: `npm install`

API requests are proxied by [frontend/vercel.json](frontend/vercel.json) to the Render service URL.

## Local validation

Backend:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:USE_FIREBASE="0"
python main.py
```

Frontend:

```powershell
cd frontend
npm.cmd install
npm.cmd run build
npm.cmd run dev
```

## Automatic deployments

Push `main` to GitHub after configuring both services. Render and Vercel can each watch the repository and deploy after successful builds.
