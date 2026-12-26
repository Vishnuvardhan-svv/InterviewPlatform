
// =====================================================
// AI INTERVIEW ASSISTANT - FRONTEND JAVASCRIPT
// =====================================================


// =====================================================
// 1. GLOBAL VARIABLES
// =====================================================

let mediaRecorder = null;
let recordingChunks = [];
let recordedBlob = null;

let currentSubject = null;
let isSpeaking = false;
let currentAudio = null;


// =====================================================
// 2. API CONFIGURATION
// =====================================================

// Your deployed Vercel backend URL
const API_BASE_URL = "https://interview-platform-stty.vercel.app";

const startInterviewApiUrl =
    `${API_BASE_URL}/start-interview`;

const submitAnswerApiUrl =
    `${API_BASE_URL}/submit-answer`;

const getFeedbackApiUrl =
    `${API_BASE_URL}/get-feedback`;


// =====================================================
// 3. DOM ELEMENTS
// =====================================================

const welcomeState = document.getElementById("welcomeState");
const interviewState = document.getElementById("interviewState");

const subjectBtns = document.querySelectorAll(".subject-btn");

const subjectBadge = document.getElementById("subjectBadge");
const subjectIcon = document.getElementById("subjectIcon");
const questionNum = document.getElementById("questionNum");

const speakingBubble = document.getElementById("speakingBubble");

const startInterviewBtn =
    document.getElementById("startInterviewBtn");

const recordBtn = document.getElementById("recordBtn");

const micIcon = document.getElementById("micIcon");
const stopIcon = document.getElementById("stopIcon");

const recordingStatus =
    document.getElementById("recordingStatus");

const submitBtn = document.getElementById("submitBtn");

const endInterviewBtn =
    document.getElementById("endInterviewBtn");

const feedbackSection =
    document.getElementById("feedbackSection");

const getFeedbackArea =
    document.getElementById("getFeedbackArea");

const getFeedbackBtn =
    document.getElementById("getFeedbackBtn");

const feedbackContent =
    document.getElementById("feedbackContent");

const feedbackSubject =
    document.getElementById("feedbackSubject");

const scoreCircle =
    document.getElementById("scoreCircle");

const scoreValue =
    document.getElementById("scoreValue");

const feedbackText =
    document.getElementById("feedbackText");

const improvementText =
    document.getElementById("improvementText");

const newInterviewBtn =
    document.getElementById("newInterviewBtn");


// =====================================================
// 4. SUBJECT ICONS
// =====================================================

const iconMap = {
    "Self Introduction": "fas fa-user text-blue-400",
    "Generative AI": "fas fa-brain text-purple-400",
    "Python": "fab fa-python text-yellow-400",
    "English": "fas fa-language text-green-400",
    "HTML": "fab fa-html5 text-orange-400",
    "CSS": "fab fa-css3-alt text-blue-400"
};


// =====================================================
// 5. CHECK REQUIRED HTML ELEMENTS
// =====================================================

const requiredElements = {
    welcomeState,
    interviewState,
    subjectBadge,
    subjectIcon,
    questionNum,
    speakingBubble,
    startInterviewBtn,
    recordBtn,
    recordingStatus,
    submitBtn,
    endInterviewBtn,
    feedbackSection,
    getFeedbackArea,
    getFeedbackBtn,
    feedbackContent,
    feedbackSubject,
    scoreCircle,
    scoreValue,
    feedbackText,
    improvementText,
    newInterviewBtn
};

for (const [name, element] of Object.entries(requiredElements)) {
    if (!element) {
        console.error(`Required HTML element not found: ${name}`);
    }
}


// =====================================================
// 6. UI STATE FUNCTIONS
// =====================================================

function showInterviewPanel(subject) {

    currentSubject = subject;

    subjectBtns.forEach((btn) => {
        btn.classList.toggle(
            "active",
            btn.dataset.subject === subject
        );
    });

    welcomeState.classList.add("hidden");

    interviewState.classList.remove("hidden");

    feedbackSection.classList.add("hidden");

    subjectBadge.textContent = subject;

    subjectIcon.className =
        (iconMap[subject] || "fas fa-user") + " text-2xl";

    questionNum.textContent = "1";

    speakingBubble.classList.add("hidden");

    startInterviewBtn.classList.remove("hidden");

    recordBtn.classList.add("hidden");

    recordBtn.disabled = true;

    submitBtn.disabled = true;

    submitBtn.classList.add("hidden");

    endInterviewBtn.disabled = true;

    recordingStatus.textContent =
        "Click Start Interview to begin";
}


function updateQuestionNumber(number) {

    questionNum.textContent = number;

}


function showSpeakingBubble() {

    speakingBubble.classList.remove("hidden");

}


function hideSpeakingBubble() {

    speakingBubble.classList.add("hidden");

}


function enableRecording() {

    recordBtn.disabled = false;

    endInterviewBtn.disabled = false;

    recordingStatus.textContent = "Click to record";

}


function disableRecording() {

    recordBtn.disabled = true;

    submitBtn.disabled = true;

    submitBtn.classList.add("hidden");

}


function showFeedbackSection() {

    feedbackSection.classList.remove("hidden");

    getFeedbackArea.classList.remove("hidden");

    feedbackContent.classList.add("hidden");

    endInterviewBtn.disabled = true;

    disableRecording();

    recordingStatus.textContent = "Interview ended";

    hideSpeakingBubble();

}


function displayFeedback(data) {

    feedbackSubject.textContent =
        data.subject || currentSubject || "Interview";

    const score = Number(data.candidate_score) || 0;

    scoreValue.textContent = score;

    const offset = 301.6 - (score / 5) * 301.6;

    scoreCircle.style.strokeDashoffset = offset;

    feedbackText.textContent =
        data.feedback || "No feedback available";

    improvementText.textContent =
        data.areas_of_improvement ||
        "No suggestions available";

    getFeedbackArea.classList.add("hidden");

    feedbackContent.classList.remove("hidden");

    recordingStatus.textContent = "Feedback generated successfully";

}


// =====================================================
// 7. RESET APPLICATION
// =====================================================

function resetToWelcome() {

    currentSubject = null;

    isSpeaking = false;

    // Stop currently playing audio
    if (currentAudio) {

        currentAudio.pause();

        currentAudio.removeAttribute("src");

        currentAudio = null;

    }

    // Stop microphone recording if active
    if (mediaRecorder &&
        mediaRecorder.state !== "inactive") {

        mediaRecorder.stop();

    }

    mediaRecorder = null;

    recordingChunks = [];

    recordedBlob = null;

    subjectBtns.forEach((btn) => {

        btn.classList.remove("active");

    });

    welcomeState.classList.remove("hidden");

    interviewState.classList.add("hidden");

    feedbackSection.classList.add("hidden");

    recordBtn.classList.remove(
        "bg-red-500",
        "text-white",
        "recording-active"
    );

    recordBtn.classList.add(
        "bg-zinc-800/80",
        "text-gray-400"
    );

    recordBtn.classList.add("hidden");

    recordBtn.disabled = true;

    startInterviewBtn.classList.remove("hidden");

    startInterviewBtn.disabled = false;

    micIcon.classList.remove("hidden");

    stopIcon.classList.add("hidden");

    submitBtn.classList.add("hidden");

    submitBtn.disabled = true;

    endInterviewBtn.disabled = true;

    speakingBubble.classList.add("hidden");

    scoreCircle.style.strokeDashoffset = 301.6;

    getFeedbackBtn.textContent = "Get Feedback";

    getFeedbackBtn.disabled = false;

    recordingStatus.textContent = "Select a subject to begin";

}


// =====================================================
// 8. NATALIE AI VOICE PLAYBACK
// =====================================================

async function handleAudioStream(response, onComplete) {

    try {

        // Check server response
        if (!response.ok) {

            const errorText = await response.text();

            throw new Error(errorText);

        }

        // Read actual MP3 audio
        const audioBlob = await response.blob();

        if (!audioBlob.size) {

            throw new Error("Empty audio received from Murf");

        }

        // Create browser audio URL
        const audioUrl = URL.createObjectURL(audioBlob);

        // Stop previous audio
        if (currentAudio) {

            currentAudio.pause();

            currentAudio = null;

        }

        // Create new audio player
        const audio = new Audio(audioUrl);

        currentAudio = audio;

        audio.preload = "auto";

        // Audio playback starts
        audio.onplay = () => {

            isSpeaking = true;

            showSpeakingBubble();

            recordBtn.disabled = true;

            recordingStatus.textContent =
                "Natalie is speaking...";

        };

        // Audio playback finishes
        audio.onended = () => {

            isSpeaking = false;

            hideSpeakingBubble();

            URL.revokeObjectURL(audioUrl);

            if (currentAudio === audio) {

                currentAudio = null;

            }

            // Execute completion callback only after speech finishes
            if (typeof onComplete === "function") {

                onComplete();

            }

        };

        // Audio playback error
        audio.onerror = () => {

            console.error(
                "Natalie audio playback failed",
                audio.error
            );

            isSpeaking = false;

            hideSpeakingBubble();

            URL.revokeObjectURL(audioUrl);

            if (currentAudio === audio) {

                currentAudio = null;

            }

            recordingStatus.textContent =
                "Unable to play Natalie's voice. Please try again.";

            enableRecording();

        };

        // Play Natalie voice
        await audio.play();

    } catch (error) {

        console.error("Audio playback error:", error);

        isSpeaking = false;

        hideSpeakingBubble();

        recordingStatus.textContent =
            "Audio playback failed: " + error.message;

        throw error;

    }

}


// =====================================================
// 9. START AUDIO RECORDING
// =====================================================

async function startRecording() {

    try {

        if (!navigator.mediaDevices ||
            !navigator.mediaDevices.getUserMedia) {

            throw new Error(
                "Microphone access is not supported by this browser."
            );

        }

        // Request microphone permission
        const stream =
            await navigator.mediaDevices.getUserMedia({
                audio: true
            });

        // Select supported audio format
        let options = {};

        if (
            MediaRecorder.isTypeSupported(
                "audio/webm;codecs=opus"
            )
        ) {

            options.mimeType = "audio/webm;codecs=opus";

        } else if (
            MediaRecorder.isTypeSupported("audio/webm")
        ) {

            options.mimeType = "audio/webm";

        }

        mediaRecorder = new MediaRecorder(stream, options);

        recordingChunks = [];

        recordedBlob = null;

        // Collect recorded audio chunks
        mediaRecorder.ondataavailable = (event) => {

            if (event.data && event.data.size > 0) {

                recordingChunks.push(event.data);

            }

        };

        // When recording stops
        mediaRecorder.onstop = () => {

            recordedBlob = new Blob(
                recordingChunks,
                {
                    type: mediaRecorder.mimeType || "audio/webm"
                }
            );

            // Release microphone
            stream.getTracks().forEach((track) => {

                track.stop();

            });

            recordingStatus.textContent =
                "Recording complete";

            submitBtn.classList.remove("hidden");

            submitBtn.disabled = recordedBlob.size === 0;

        };

        // Start recording
        mediaRecorder.start();

        recordBtn.classList.remove(
            "bg-zinc-800/80",
            "text-gray-400"
        );

        recordBtn.classList.add(
            "bg-red-500",
            "text-white",
            "recording-active"
        );

        micIcon.classList.add("hidden");

        stopIcon.classList.remove("hidden");

        recordingStatus.textContent = "Recording...";

        submitBtn.classList.add("hidden");

        submitBtn.disabled = true;

        endInterviewBtn.disabled = true;

    } catch (error) {

        console.error("Microphone error:", error);

        recordingStatus.textContent =
            "Microphone error: " + error.message;

        enableRecording();

    }

}


// =====================================================
// 10. STOP AUDIO RECORDING
// =====================================================

function stopRecording() {

    if (
        mediaRecorder &&
        mediaRecorder.state !== "inactive"
    ) {

        mediaRecorder.stop();

        recordBtn.classList.remove(
            "bg-red-500",
            "text-white",
            "recording-active"
        );

        recordBtn.classList.add(
            "bg-zinc-800/80",
            "text-gray-400"
        );

        micIcon.classList.remove("hidden");

        stopIcon.classList.add("hidden");

        recordingStatus.textContent =
            "Processing recording...";

    }

}


// =====================================================
// 11. START INTERVIEW API
// =====================================================

async function startInterview() {

    if (!currentSubject) {

        alert("Please select an interview subject.");

        return;

    }

    startInterviewBtn.disabled = true;

    startInterviewBtn.classList.add("hidden");

    recordBtn.classList.remove("hidden");

    recordBtn.disabled = true;

    recordingStatus.textContent =
        "Connecting to Natalie...";

    try {

        const response = await fetch(
            startInterviewApiUrl,
            {
                method: "POST",

                credentials: "same-origin",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    subject: currentSubject
                })
            }
        );

        const contentType =
            response.headers.get("content-type") || "";

        if (contentType.includes("audio/mpeg")) {

            const questionNumber =
                response.headers.get("X-Question-Number");

            if (questionNumber) {

                updateQuestionNumber(questionNumber);

            }

            // Natalie speaks the first question
            await handleAudioStream(response, () => {

                enableRecording();

            });

        } else {

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.error || "Unable to start interview."
                );

            }

            console.log("First question:", data.question);

            enableRecording();

        }

    } catch (error) {

        console.error("Start interview error:", error);

        recordingStatus.textContent =
            error.message || "Backend connection failed.";

        hideSpeakingBubble();

        recordBtn.classList.add("hidden");

        startInterviewBtn.classList.remove("hidden");

        startInterviewBtn.disabled = false;

    }

}


// =====================================================
// 12. SUBMIT ANSWER API
// =====================================================

async function submitAnswer() {

    if (!recordedBlob || recordedBlob.size === 0) {

        alert("Please record your answer first.");

        return;

    }

    disableRecording();

    recordingStatus.textContent =
        "Submitting your answer...";

    const formData = new FormData();

    formData.append(
        "audio",
        recordedBlob,
        "answer.webm"
    );

    try {

        const response = await fetch(
            submitAnswerApiUrl,
            {
                method: "POST",

                credentials: "same-origin",

                body: formData
            }
        );

        const contentType =
            response.headers.get("content-type") || "";

        const isComplete =
            response.headers.get("X-Interview-Complete") === "true";

        const questionNumber =
            response.headers.get("X-Question-Number");

        if (questionNumber) {

            updateQuestionNumber(questionNumber);

        }

        if (contentType.includes("audio/mpeg")) {

            // Clear old recording data
            recordedBlob = null;

            recordingChunks = [];

            // Natalie speaks the next question or completion message
            await handleAudioStream(response, () => {

                if (isComplete) {

                    // Show feedback only after Natalie finishes speaking
                    showFeedbackSection();

                } else {

                    enableRecording();

                }

            });

        } else {

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.error || "Unable to submit answer."
                );

            }

            console.log("Answer submitted:", data);

            recordedBlob = null;

            recordingChunks = [];

            if (isComplete) {

                showFeedbackSection();

            } else {

                enableRecording();

            }

        }

    } catch (error) {

        console.error("Submit answer error:", error);

        recordingStatus.textContent =
            error.message || "Unable to submit answer.";

        hideSpeakingBubble();

        enableRecording();

    }

}


// =====================================================
// 13. END INTERVIEW
// =====================================================

async function endInterview() {

    const confirmation = confirm(
        "End interview and generate your feedback?"
    );

    if (!confirmation) {

        return;

    }

    disableRecording();

    endInterviewBtn.disabled = true;

    recordingStatus.textContent =
        "Ending interview...";

    await getFeedback();

}


// =====================================================
// 14. GET FEEDBACK API
// =====================================================

async function getFeedback() {

    showFeedbackSection();

    getFeedbackBtn.textContent =
        "Generating feedback...";

    getFeedbackBtn.disabled = true;

    recordingStatus.textContent =
        "Analyzing your interview answers...";

    try {

        const response = await fetch(
            getFeedbackApiUrl,
            {
                method: "POST",

                credentials: "same-origin",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({})
            }
        );

        const data = await response.json();

        if (!response.ok || !data.success) {

            throw new Error(
                data.error || "Feedback generation failed."
            );

        }

        // Display feedback on screen
        displayFeedback(data.feedback);

        getFeedbackBtn.textContent =
            "Feedback Generated";

    } catch (error) {

        console.error("Feedback error:", error);

        recordingStatus.textContent =
            error.message || "Unable to generate feedback.";

        getFeedbackBtn.textContent =
            "Error - Retry";

        getFeedbackBtn.disabled = false;

    }

}


// =====================================================
// 15. SUBJECT BUTTON EVENT LISTENERS
// =====================================================

subjectBtns.forEach((btn) => {

    btn.addEventListener("click", () => {

        const subject = btn.dataset.subject;

        if (!subject) {

            return;

        }

        if (currentSubject === subject) {

            return;

        }

        resetToWelcome();

        showInterviewPanel(subject);

    });

});


// =====================================================
// 16. START INTERVIEW BUTTON
// =====================================================

startInterviewBtn.addEventListener(
    "click",
    startInterview
);


// =====================================================
// 17. RECORD BUTTON
// =====================================================

recordBtn.addEventListener("click", () => {

    if (isSpeaking || recordBtn.disabled) {

        return;

    }

    if (
        !mediaRecorder ||
        mediaRecorder.state === "inactive"
    ) {

        startRecording();

    } else {

        stopRecording();

    }

});


// =====================================================
// 18. SUBMIT ANSWER BUTTON
// =====================================================

submitBtn.addEventListener(
    "click",
    submitAnswer
);


// =====================================================
// 19. END INTERVIEW BUTTON
// =====================================================

endInterviewBtn.addEventListener(
    "click",
    endInterview
);


// =====================================================
// 20. GET FEEDBACK BUTTON
// =====================================================

getFeedbackBtn.addEventListener(
    "click",
    getFeedback
);


// =====================================================
// 21. NEW INTERVIEW BUTTON
// =====================================================

newInterviewBtn.addEventListener(
    "click",
    resetToWelcome
);


// =====================================================
// 22. INITIAL APPLICATION STATE
// =====================================================

document.addEventListener("DOMContentLoaded", () => {

    console.log(
        "AI Interview Assistant initialized successfully."
    );

});
