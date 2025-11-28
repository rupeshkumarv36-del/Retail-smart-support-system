const API_URL = "http://127.0.0.1:8000/chat"; // change if backend URL different

const chatWindow = document.getElementById("chat-window");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const micBtn = document.getElementById("mic-btn");
const newChatBtn = document.getElementById("new-chat-btn");
const promptButtons = document.querySelectorAll(".prompt-btn");

let recognition = null;

// ---------- UI Helpers ----------
function addMessage(text, sender = "bot", extraClass = "") {
  const row = document.createElement("div");
  row.className = `message-row ${sender}`;

  const bubble = document.createElement("div");
  bubble.className = `message-bubble ${extraClass}`;
  bubble.textContent = text;

  row.appendChild(bubble);
  chatWindow.appendChild(row);
  chatWindow.scrollTop = chatWindow.scrollHeight;

  return row; // so we can remove typing bubble
}

async function sendMessage(messageFromButton) {
  const message = messageFromButton ?? userInput.value.trim();
  if (!message) return;

  addMessage(message, "user");
  userInput.value = "";

  // typing indicator
  const typingRow = addMessage("Thinking...", "bot", "typing");

  try {
    const res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message })
    });

    const data = await res.json();
    chatWindow.removeChild(typingRow);
    addMessage(data.reply, "bot");
    speak(data.reply);
  } catch (err) {
    console.error(err);
    chatWindow.removeChild(typingRow);
    addMessage("⚠ I couldn't reach the server. Is the backend running?", "bot");
  }
}

// ---------- Text to Speech ----------
function speak(text) {
  if (!("speechSynthesis" in window)) return;
  //const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "en-IN"; // change to 'hi-IN' for Hindi
  window.speechSynthesis.speak(utterance);
}


// ---------- Speech to Text ----------
function setupSpeechRecognition() {
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    console.warn("Speech recognition not supported.");
    return;
  }

  recognition = new SpeechRecognition();
  recognition.lang = "en-IN";
  recognition.continuous = false;
  recognition.interimResults = false;


  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    userInput.value = transcript;
    sendMessage(transcript);
  };

  recognition.onerror = (event) => {
    micBtn.classList.remove("listening");
    addMessage("⚠ Voice error: " + event.error, "bot");
  };
}

// ---------- Event Listeners ----------
sendBtn.addEventListener("click", () => sendMessage());

userInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendMessage();
});

micBtn.addEventListener("click", () => {
  if (!recognition) {
    addMessage("Voice not supported in this browser.", "bot");
    return;
  }
  recognition.start();
});

newChatBtn.addEventListener("click", () => {
  chatWindow.innerHTML = "";
  addMessage(
    "Hi, I’m RetailSense – your AI-powered shopping assistant. Ask me about products, prices, comparisons, or offers!",
    "bot"
  );
});

promptButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    const prompt = btn.getAttribute("data-prompt");
    sendMessage(prompt);
  });
});

// ---------- Init ----------
addMessage(
  "Hi, I’m RetailSense – your AI-powered shopping assistant. Ask me about products, prices, comparisons, or offers!",
  "bot"
);
setupSpeechRecognition();
