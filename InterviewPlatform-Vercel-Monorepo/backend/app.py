
import os
import json
import time
import requests
from flask_cors import CORS
from flask import Flask, request, jsonify, Response, session
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

load_dotenv()

# --------------------------------------------------
# FLASK APPLICATION CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("VERCEL") == "1",
    MAX_CONTENT_LENGTH=20 * 1024 * 1024
)
CORS(
    app,
    resources={r"/*": {
        "origins": [
            "https://interviewplatform-frontend-54ps.vercel.app"
        ]
    }},
    supports_credentials=True
)
# --------------------------------------------------
# API KEYS
# --------------------------------------------------

GEMINI_API_KEY = (
    os.getenv("GEMINI_API_KEY")
    or os.getenv("GOOGLE_API_KEY")
)

ASSEMBLYAI_API_KEY = os.getenv("ASSEMBLYAI_API_KEY")
MURF_API_KEY = os.getenv("MURF_API_KEY")

# --------------------------------------------------
# GEMINI MODEL
# --------------------------------------------------

if GEMINI_API_KEY:
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=GEMINI_API_KEY,
        temperature=0.7
    )
else:
    llm = None


# --------------------------------------------------
# GENERAL HELPER FUNCTIONS
# --------------------------------------------------

MAX_QUESTIONS = 5


def check_api_keys():
    """Check whether all required API keys are configured."""

    missing = []

    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")

    if not ASSEMBLYAI_API_KEY:
        missing.append("ASSEMBLYAI_API_KEY")

    if not MURF_API_KEY:
        missing.append("MURF_API_KEY")

    if missing:
        raise ValueError(
            "Missing environment variables: " + ", ".join(missing)
        )


def ask_gemini(prompt):
    """Send a prompt to Gemini and return its response."""

    if llm is None:
        raise ValueError("Gemini API key is not configured.")

    response = llm.invoke([
        SystemMessage(
            content="You are Natalie, a professional and friendly AI interviewer."
        ),
        HumanMessage(content=prompt)
    ])

    return response.content.strip()


# --------------------------------------------------
# MURF AI TEXT-TO-SPEECH
# --------------------------------------------------

def audio_stream(text):
    """
    Convert text into speech using Murf AI.
    Returns actual MP3 audio bytes.
    """

    if not MURF_API_KEY:
        raise ValueError("MURF_API_KEY is not configured.")

    url = "https://global.api.murf.ai/v1/speech/stream"

    headers = {
        "api-key": MURF_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg"
    }

    payload = {
        "text": text,
        "voiceId": "en-US-natalie",
        "model": "FALCON",
        "locale": "en-US",
        "sampleRate": 24000,
        "format": "MP3"
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    if not response.content:
        raise ValueError("Murf returned empty audio.")

    return response.content


def audio_response(text, extra_headers=None):
    """Create an HTTP response containing MP3 audio."""

    audio_data = audio_stream(text)

    headers = {
        "Cache-Control": "no-store"
    }

    if extra_headers:
        headers.update(extra_headers)

    return Response(
        audio_data,
        mimetype="audio/mpeg",
        headers=headers
    )


# --------------------------------------------------
# ASSEMBLYAI SPEECH-TO-TEXT
# --------------------------------------------------

def transcribe_audio(audio_file):
    """
    Upload recorded audio to AssemblyAI,
    wait for transcription, and return the text.
    """

    if not ASSEMBLYAI_API_KEY:
        raise ValueError("ASSEMBLYAI_API_KEY is not configured.")

    headers = {
        "authorization": ASSEMBLYAI_API_KEY
    }

    # Upload audio file
    upload_url = "https://api.assemblyai.com/v2/upload"

    upload_response = requests.post(
        upload_url,
        headers=headers,
        data=audio_file.read(),
        timeout=120
    )

    upload_response.raise_for_status()

    audio_url = upload_response.json().get("upload_url")

    if not audio_url:
        raise ValueError("AssemblyAI audio upload failed.")

    # Request transcription
    transcript_url = "https://api.assemblyai.com/v2/transcript"

    transcript_response = requests.post(
        transcript_url,
        headers={
            **headers,
            "Content-Type": "application/json"
        },
        json={
            "audio_url": audio_url
        },
        timeout=60
    )

    transcript_response.raise_for_status()

    transcript_id = transcript_response.json()["id"]

    # Poll for transcription result
    polling_url = f"{transcript_url}/{transcript_id}"

    for _ in range(60):

        result_response = requests.get(
            polling_url,
            headers=headers,
            timeout=30
        )

        result_response.raise_for_status()

        result = result_response.json()

        status = result.get("status")

        if status == "completed":
            transcript = result.get("text", "")

            if not transcript.strip():
                raise ValueError("No speech was detected in the recording.")

            return transcript

        if status == "error":
            raise ValueError(
                result.get("error", "AssemblyAI transcription failed.")
            )

        time.sleep(2)

    raise TimeoutError("Audio transcription took too long.")


# --------------------------------------------------
# INTERVIEW QUESTION GENERATION
# --------------------------------------------------

def generate_first_question(subject):
    """Generate the first interview question."""

    prompt = f"""
    Start a professional interview about: {subject}.

    Ask only ONE relevant interview question.

    Keep the question clear, natural and suitable for a candidate.
    Do not provide the answer.
    Do not add unnecessary explanations.
    """

    return ask_gemini(prompt)


def generate_next_question(subject, history, candidate_answer):
    """Generate the next question based on the candidate's answer."""

    conversation = ""

    for item in history:
        conversation += (
            f"Question: {item['question']}\n"
            f"Candidate answer: {item['answer']}\n\n"
        )

    prompt = f"""
    You are conducting a professional interview about {subject}.

    Previous interview conversation:

    {conversation}

    Latest candidate answer:
    {candidate_answer}

    Generate the next interview question.

    Requirements:
    - Ask only ONE question.
    - Make it relevant to the subject.
    - Consider the candidate's previous answers.
    - Gradually adjust the difficulty.
    - Do not give the answer.
    - Do not repeat previous questions.
    """

    return ask_gemini(prompt)


# --------------------------------------------------
# HEALTH CHECK ROUTES
# --------------------------------------------------

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "success": True,
        "message": "AI Interview Assistant backend is running."
    })


@app.route("/health", methods=["GET"])
@app.route("/api/health", methods=["GET"])
@app.route("/api/index.py/health", methods=["GET"])
def health():
    return jsonify({
        "success": True,
        "status": "healthy",
        "gemini_configured": bool(GEMINI_API_KEY),
        "assemblyai_configured": bool(ASSEMBLYAI_API_KEY),
        "murf_configured": bool(MURF_API_KEY)
    })


# --------------------------------------------------
# START INTERVIEW
# --------------------------------------------------

@app.route("/start-interview", methods=["POST"])
@app.route("/api/start-interview", methods=["POST"])
@app.route("/api/index.py/start-interview", methods=["POST"])
def start_interview():

    try:
        check_api_keys()

        data = request.get_json(silent=True) or {}

        raw_subject = data.get("subject", "")

        if isinstance(raw_subject, list):
            raw_subject = ", ".join(str(item) for item in raw_subject)
        
        elif raw_subject is None:
            raw_subject = ""
        
        elif not isinstance(raw_subject, str):
            raw_subject = str(raw_subject)
        
        subject = raw_subject.strip()

        if not subject:
            return jsonify({
                "success": False,
                "error": "Please select an interview subject."
            }), 400

        # Reset interview session
        session["subject"] = subject
        session["history"] = []
        session["question_count"] = 1

        # Generate first question
        question = generate_first_question(subject)

        # Store question in session
        session["current_question"] = question

        # Natalie speaks the question
        return audio_response(
            question,
            {
                "X-Question-Number": "1",
                "X-Interview-Complete": "false"
            }
        )

    except Exception as error:
        app.logger.exception("Start interview error")

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


# --------------------------------------------------
# SUBMIT CANDIDATE ANSWER
# --------------------------------------------------

@app.route("/submit-answer", methods=["POST"])
@app.route("/api/submit-answer", methods=["POST"])
@app.route("/api/index.py/submit-answer", methods=["POST"])
def submit_answer():

    try:
        check_api_keys()

        # Check whether an interview exists
        subject = session.get("subject")

        if not subject:
            return jsonify({
                "success": False,
                "error": "No active interview. Please start an interview."
            }), 400

        # Get recorded audio
        audio_file = request.files.get("audio")

        if not audio_file:
            return jsonify({
                "success": False,
                "error": "No audio file received."
            }), 400

        # Convert candidate speech into text
        candidate_answer = transcribe_audio(audio_file)

        history = session.get("history", [])

        current_question = session.get("current_question")

        if not current_question:
            return jsonify({
                "success": False,
                "error": "Current interview question was not found."
            }), 400

        # Store question and candidate answer
        history.append({
            "question": current_question,
            "answer": candidate_answer
        })

        session["history"] = history

        question_count = session.get("question_count", 1)

        # Check whether interview is complete
        if question_count >= MAX_QUESTIONS:

            session["interview_complete"] = True

            completion_message = (
                "Thank you for completing the interview. "
                "Your answers have been recorded. "
                "You can now generate your interview feedback."
            )

            return audio_response(
                completion_message,
                {
                    "X-Interview-Complete": "true",
                    "X-Question-Number": str(question_count)
                }
            )

        # Generate next question
        next_question = generate_next_question(
            subject,
            history,
            candidate_answer
        )

        next_count = question_count + 1

        session["current_question"] = next_question
        session["question_count"] = next_count
        session["interview_complete"] = False

        return audio_response(
            next_question,
            {
                "X-Interview-Complete": "false",
                "X-Question-Number": str(next_count)
            }
        )

    except Exception as error:
        app.logger.exception("Submit answer error")

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


# --------------------------------------------------
# GENERATE INTERVIEW FEEDBACK
# --------------------------------------------------

@app.route("/get-feedback", methods=["POST"])
@app.route("/api/get-feedback", methods=["POST"])
@app.route("/api/index.py/get-feedback", methods=["POST"])
def get_feedback():

    try:
        check_api_keys()

        subject = session.get("subject")
        history = session.get("history", [])

        if not subject:
            return jsonify({
                "success": False,
                "error": "No interview session found."
            }), 400

        if not history:
            return jsonify({
                "success": False,
                "error": "No interview answers are available."
            }), 400

        # Prepare interview conversation
        conversation = ""

        for index, item in enumerate(history, start=1):
            conversation += f"""
            Question {index}: {item['question']}

            Candidate Answer: {item['answer']}

            """

        prompt = f"""
        Evaluate the following candidate interview.

        Subject: {subject}

        Interview conversation:
        {conversation}

        Evaluate the candidate based on:
        - Technical or subject knowledge
        - Clarity of communication
        - Accuracy of answers
        - Confidence and explanation
        - Overall interview performance

        Return ONLY valid JSON in this exact format:

        {{
            "candidate_score": 4,
            "feedback": "Detailed feedback about the candidate.",
            "areas_of_improvement": "Specific suggestions for improvement."
        }}

        candidate_score must be a number between 0 and 5.
        Do not include Markdown or code fences.
        """

        response_text = ask_gemini(prompt)

        # Extract JSON from Gemini response
        start = response_text.find("{")
        end = response_text.rfind("}")

        if start == -1 or end == -1:
            raise ValueError("Gemini returned an invalid feedback format.")

        feedback = json.loads(response_text[start:end + 1])

        score = float(feedback.get("candidate_score", 0))
        score = max(0, min(5, score))

        return jsonify({
            "success": True,
            "feedback": {
                "subject": subject,
                "candidate_score": score,
                "feedback": feedback.get("feedback", ""),
                "areas_of_improvement": feedback.get(
                    "areas_of_improvement", ""
                )
            }
        })

    except Exception as error:
        app.logger.exception("Feedback generation error")

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


# --------------------------------------------------
# LOCAL DEVELOPMENT
# --------------------------------------------------

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=False
    )
