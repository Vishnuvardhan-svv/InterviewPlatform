import os, json, base64, tempfile
import requests
import assemblyai as aai
from flask import Flask, request, jsonify, Response, session
from flask_cors import CORS
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
MURF_API_KEY = os.getenv("MURF_API_KEY")
ASSEMBLYAI_API_KEY = os.getenv("ASSEMBLYAI_API_KEY")

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or "local-development-only-change-this"
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("VERCEL") == "1",
    SESSION_COOKIE_NAME="interview_session",
    MAX_CONTENT_LENGTH=20 * 1024 * 1024,
)
CORS(app, supports_credentials=True)
if ASSEMBLYAI_API_KEY:
    aai.settings.api_key = ASSEMBLYAI_API_KEY

model = None
def get_model():
    global model
    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY is not configured in Vercel.")
    if model is None:
        model = init_chat_model("google_genai:gemini-2.5-flash", api_key=GOOGLE_API_KEY)
    return model

INTERVIEW_PROMPT = """You are Natalie, a friendly and conversational interviewer.
Conduct a concise {subject} interview. Ask exactly 5 questions total.
Keep each question short (1-2 sentences). Acknowledge only what the candidate
actually said, adapt the next question to their answer, and be warm and concise."""

def generate_text(messages):
    result = get_model().invoke(messages)
    return getattr(result, "content", str(result))

def audio_stream(text):
    if not MURF_API_KEY:
        raise RuntimeError("MURF_API_KEY is missing")

    url = "https://global.api.murf.ai/v1/speech/stream"

    payload = {
        "text": text,
        "voiceId": "en-US-natalie",
        "model": "FALCON",
        "locale": "en-US",
        "sampleRate": 24000,
        "format": "MP3"
    }

    headers = {
        "Content-Type": "application/json",
        "api-key": MURF_API_KEY
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=(15, 120)
    )

    response.raise_for_status()

    if not response.content:
        raise RuntimeError("Murf returned empty audio")

    return response.content

def speech_to_text(audio_path):
    if not ASSEMBLYAI_API_KEY:
        raise RuntimeError("ASSEMBLYAI_API_KEY is not configured in Vercel.")
    transcriber = aai.Transcriber()
    config = aai.TranscriptionConfig(
        speech_models=["universal-3-pro", "universal-2"],
        language_detection=True, speaker_labels=True
    )
    transcript = transcriber.transcribe(audio_path, config=config)
    if transcript.status == aai.TranscriptStatus.error:
        raise RuntimeError(transcript.error)
    return transcript.text or ""

@app.get("/")
@app.get("/health")
@app.get("/api/health")
@app.get("/api/index.py/health")
def health():
    return jsonify(success=True, status="healthy", message="AI Interview Assistant API is running.")

@app.post("/start-interview")
@app.post("/api/start-interview")
@app.post("/api/index.py/start-interview")
def start_interview():
    try:
        data = request.get_json(silent=True) or {}
        subject = str(data.get("subject") or "Python")[:100]
        session.clear()
        session["subject"] = subject
        session["question_count"] = 1
        session["history"] = []
        first = generate_text([
            SystemMessage(content=INTERVIEW_PROMPT.format(subject=subject)),
            HumanMessage(content=f"Start the {subject} interview with a warm greeting and ask question 1 of 5.")
        ])
        session["history"] = [{"role": "assistant", "content": first}]
        return Response(
            audio_stream(first),
            mimetype="audio/mpeg"
        )
    except Exception as e:
        app.logger.exception("Start interview failed")
        return jsonify(success=False, error=str(e)), 500

@app.post("/submit-answer")
@app.post("/api/submit-answer")
@app.post("/api/index.py/submit-answer")
def submit_answer():
    path = None
    try:
        if not session.get("subject"):
            return jsonify(success=False, error="Please start an interview first."), 400
        if "audio" not in request.files:
            return jsonify(success=False, error="Audio file is required."), 400
        f = tempfile.NamedTemporaryFile(delete=False, suffix=".webm")
        path = f.name
        f.close()
        request.files["audio"].save(path)
        answer = speech_to_text(path).strip() or "[Candidate provided an unclear verbal response]"
        history = session.get("history", [])
        history.append({"role": "user", "content": answer})
        count = int(session.get("question_count", 1))
        subject = session["subject"]
        messages = [SystemMessage(content=INTERVIEW_PROMPT.format(subject=subject))]
        for item in history:
            messages.append(AIMessage(content=item["content"]) if item["role"] == "assistant"
                            else HumanMessage(content=item["content"]))
        if count >= 5:
            closing = generate_text(messages + [HumanMessage(content="Briefly acknowledge the candidate's fifth answer and tell them the interview is complete. Do not ask another question.")])
            history.append({"role": "assistant", "content": closing})
            session["history"] = history
            return Response(
                audio_stream(closing),
                mimetype="audio/mpeg",
                headers={"X-Interview-Complete": "true"}
            )
        next_count = count + 1
        prompt = f"The candidate answered question {count}: {answer}\nAcknowledge their actual answer briefly, then ask question {next_count} of 5. Ask only one question."
        question = generate_text(messages + [HumanMessage(content=prompt)])
        history.append({"role": "assistant", "content": question})
        session["history"] = history
        session["question_count"] = next_count
       return Response(
            audio_stream(question),
            mimetype="audio/mpeg",
            headers={"X-Question-Number": str(next_count)}
        )
    except Exception as e:
        app.logger.exception("Submit answer failed")
        return jsonify(success=False, error=str(e)), 500
    finally:
        if path and os.path.exists(path):
            os.remove(path)

@app.post("/get-feedback")
@app.post("/api/get-feedback")
@app.post("/api/index.py/get-feedback")
def get_feedback():
    try:
        history = session.get("history")
        subject = session.get("subject")
        if not history or not subject:
            return jsonify(success=False, error="No interview found in this browser session."), 400
        transcript = "\n".join(
            ("Interviewer: " if x["role"] == "assistant" else "Candidate: ") + x["content"]
            for x in history
        )
        prompt = f"""Based on this complete {subject} interview, return valid JSON only:
{{"subject":"{subject}","candidate_score":1,"feedback":"Specific strengths with examples","areas_of_improvement":"Constructive suggestions"}}
Use a candidate_score from 1 to 5. Interview transcript:
{transcript}"""
        raw = generate_text([HumanMessage(content=prompt)]).strip()
        if raw.startswith("```"):
            raw = raw.split("```", 2)[1].strip()
            if raw.lower().startswith("json"):
                raw = raw[4:].strip()
        result = json.loads(raw)
        return jsonify(success=True, feedback=result)
    except Exception as e:
        app.logger.exception("Feedback failed")
        return jsonify(success=False, error=str(e)), 500
