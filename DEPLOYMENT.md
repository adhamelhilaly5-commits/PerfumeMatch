# PerfumeMatch Production Deployment

## Architecture

- Frontend: React/Vite on Vercel
- Backend: Flask Python Function on Vercel
- Database and authentication data: Firebase Firestore
- Images: Cloudinary URLs
- Source control: GitHub, automatic deploy from `main`

## Vercel environment variables

Set these in the Vercel project dashboard:

| Variable | Purpose |
|---|---|
| `USE_FIREBASE` | Set to `1` for Firestore |
| `FIREBASE_CREDENTIALS_JSON` | Complete Firebase service-account JSON as one environment value |
| `FIRESTORE_COLLECTION` | Firestore perfume collection, normally `perfumes` |
| `FIRESTORE_CACHE_HOURS` | Local perfume cache lifetime |
| `SECRET_KEY` | Stable random signing key; Render can generate this |
| `ADMIN_EMAILS` | Comma-separated administrator emails |

Do not set or print `FIREBASE_CREDENTIALS_JSON` in source files or logs.

The root [vercel.json](vercel.json) deploys the React frontend and Flask backend as separate Vercel services.
The backend uses the quantized ONNX copy of `all-MiniLM-L6-v2` to avoid the PyTorch runtime.

## Vercel configuration

Deploy from the repository root.

- Build command: `cd frontend && npm install && npm run build`
- Output directory: `frontend/dist`
- API entrypoint: `api/index.py`
- Python dependencies: repository root `requirements.txt`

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
