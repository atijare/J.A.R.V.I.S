import React from "react";
import { createRoot } from "react-dom/client";
import { Send, Settings, Terminal } from "lucide-react";
import "./styles.css";

const API_URL = "http://127.0.0.1:8000/chat";

const INITIAL_MESSAGES = [
  {
    role: "assistant",
    content: "Good evening, Sir. J.A.R.V.I.S is online.",
  },
];

function App() {
  const [messages, setMessages] = React.useState(INITIAL_MESSAGES);
  const [input, setInput] = React.useState("");
  const [isSending, setIsSending] = React.useState(false);

  async function sendMessage(event) {
    event.preventDefault();

    const message = input.trim();

    if (!message || isSending) {
      return;
    }

    setMessages((currentMessages) => [
      ...currentMessages,
      {
        role: "user",
        content: message,
      },
    ]);
    setInput("");
    setIsSending(true);

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message,
        }),
      });

      if (!response.ok) {
        throw new Error(`Backend returned ${response.status}`);
      }

      const data = await response.json();

      setMessages((currentMessages) => [
        ...currentMessages,
        {
          role: "assistant",
          content: data.jarvis_response,
        },
      ]);
    } catch (error) {
      setMessages((currentMessages) => [
        ...currentMessages,
        {
          role: "assistant",
          content:
            "Sir, I could not reach the backend. Please make sure FastAPI is running on port 8000.",
        },
      ]);
    } finally {
      setIsSending(false);
    }
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">J</div>
          <div>
            <h1>J.A.R.V.I.S</h1>
            <p>Local assistant</p>
          </div>
        </div>

        <nav className="nav-list" aria-label="Application views">
          <button className="nav-item active" type="button" title="Chat">
            <Terminal size={18} />
            <span>Chat</span>
          </button>
          <button className="nav-item" type="button" title="Settings">
            <Settings size={18} />
            <span>Settings</span>
          </button>
        </nav>

        <div className="status-panel">
          <span className="status-dot" />
          <div>
            <strong>Backend</strong>
            <p>127.0.0.1:8000</p>
          </div>
        </div>
      </aside>

      <section className="chat-panel" aria-label="JARVIS chat">
        <header className="chat-header">
          <div>
            <p className="eyebrow">Assistant Console</p>
            <h2>Conversation</h2>
          </div>
          <div className="model-pill">Qwen via Ollama</div>
        </header>

        <section className="jarvis-stage" aria-label="Animated JARVIS interface">
          <div className={`brain-display ${isSending ? "thinking" : ""}`}>
            <svg
              aria-hidden="true"
              className="brain-visual"
              viewBox="0 0 420 300"
            >
              <defs>
                <filter id="brainGlow" x="-30%" y="-30%" width="160%" height="160%">
                  <feGaussianBlur stdDeviation="3" result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
              </defs>
              <path
                className="brain-outline"
                d="M151 229c-33-3-57-25-57-57 0-16 7-31 19-42-1-4-2-8-2-13 0-27 22-49 49-49 7 0 14 2 20 4 10-20 31-34 55-34 30 0 55 21 61 50 24 3 42 23 42 48 0 12-4 23-12 32 7 9 11 20 11 32 0 29-24 53-53 53H151Z"
              />
              <path
                className="brain-fold fold-a"
                d="M148 128c15-22 43-25 61-8 13 12 14 33-4 44-20 12-51 5-62 27"
              />
              <path
                className="brain-fold fold-b"
                d="M227 78c-22 16-24 42-4 58 17 14 45 7 58 28 11 18-5 39-27 42"
              />
              <path
                className="brain-fold fold-c"
                d="M174 91c-8 26 8 45 33 47 24 2 39 16 36 39-2 17-18 29-39 31"
              />
              <path
                className="brain-fold fold-d"
                d="M278 102c-17 9-23 26-13 41 9 13 27 17 40 30 12 13 10 33-9 43"
              />
              <path
                className="brain-fold fold-e"
                d="M128 169c17-7 36-4 49 9 12 12 15 29 7 46"
              />
              <g className="synapse-nodes">
                <circle cx="148" cy="128" r="4" />
                <circle cx="205" cy="164" r="4" />
                <circle cx="227" cy="78" r="4" />
                <circle cx="281" cy="164" r="4" />
                <circle cx="184" cy="224" r="4" />
                <circle cx="296" cy="216" r="4" />
              </g>
            </svg>

            <div className="brain-waves" aria-hidden="true">
              <span />
              <span />
              <span />
              <span />
            </div>

            <div className="brain-label">
              <strong>J.A.R.V.I.S</strong>
              <span>{isSending ? "Neural activity" : "Cognitive standby"}</span>
            </div>
          </div>
        </section>

        <div className="message-list">
          {messages.map((message, index) => (
            <article
              className={`message ${message.role}`}
              key={`${message.role}-${index}`}
            >
              <div className="message-author">
                {message.role === "assistant" ? "J.A.R.V.I.S" : "You"}
              </div>
              <p>{message.content}</p>
            </article>
          ))}

          {isSending ? (
            <article className="message assistant pending">
              <div className="message-author">J.A.R.V.I.S</div>
              <p>Thinking...</p>
            </article>
          ) : null}
        </div>

        <form className="composer" onSubmit={sendMessage}>
          <input
            aria-label="Message JARVIS"
            onChange={(event) => setInput(event.target.value)}
            placeholder="Message J.A.R.V.I.S"
            value={input}
          />
          <button aria-label="Send message" disabled={isSending} type="submit">
            <Send size={18} />
          </button>
        </form>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
