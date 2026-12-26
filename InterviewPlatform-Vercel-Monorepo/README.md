# AI Interview Assistant — Vercel Monorepo

Single GitHub repository and single Vercel project. Frontend and Python Flask API are deployed together.

## Deploy
1. Extract this ZIP and push the contents of `InterviewPlatform-Vercel-Monorepo` to GitHub.
2. Import the repository into Vercel. Set Root Directory to `./` (repository root).
3. Add these Vercel Environment Variables:
   - `GOOGLE_API_KEY` — Gemini API key
   - `MURF_API_KEY` — Murf API key
   - `ASSEMBLYAI_API_KEY` — AssemblyAI API key
   - `FLASK_SECRET_KEY` — long random secret, separate from the API keys
4. Deploy. No Render service and no frontend API URL are required.

## Routes
- `/` frontend
- `/api/health`
- `/api/start-interview`
- `/api/submit-answer`
- `/api/get-feedback`

## Important limitations
Interview state is stored in Flask's signed browser session cookie instead of process memory, so requests can be handled by different serverless instances. Keep answers short because the session cookie is sent with every request.

Vercel function duration and request/body limits still apply. Audio transcription and Murf streaming may exceed limits on some plans. The function is configured for a 300-second maximum where supported. Test the complete microphone flow after deployment.

For local development: install `requirements.txt`, set environment variables, then run `flask --app backend.app run`.
