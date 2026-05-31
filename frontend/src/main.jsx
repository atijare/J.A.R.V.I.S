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

      <section className="workspace" aria-label="JARVIS workspace">
        <section className="jarvis-stage" aria-label="Animated JARVIS interface">
          <div className={`hologram-display ${isSending ? "thinking" : ""}`}>
            <svg
              aria-hidden="true"
              className="hologram-visual"
              viewBox="0 0 420 300"
            >
              <defs>
                <radialGradient id="hologramCore" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#fff7ad" stopOpacity="1" />
                  <stop offset="38%" stopColor="#f59e0b" stopOpacity="0.62" />
                  <stop offset="100%" stopColor="#7c2d12" stopOpacity="0" />
                </radialGradient>
                <filter id="hologramGlow" x="-40%" y="-40%" width="180%" height="180%">
                  <feGaussianBlur stdDeviation="4" result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
              </defs>

              <g className="hologram-shell" filter="url(#hologramGlow)">
                <circle cx="210" cy="150" r="88" />
                <ellipse cx="210" cy="150" rx="118" ry="42" />
                <ellipse cx="210" cy="150" rx="42" ry="118" />
                <ellipse cx="210" cy="150" rx="102" ry="72" transform="rotate(-28 210 150)" />
                <ellipse cx="210" cy="150" rx="102" ry="72" transform="rotate(28 210 150)" />
              </g>

              <g className="hologram-spokes">
                <line x1="210" y1="150" x2="110" y2="122" />
                <line x1="210" y1="150" x2="306" y2="106" />
                <line x1="210" y1="150" x2="326" y2="176" />
                <line x1="210" y1="150" x2="160" y2="232" />
                <line x1="210" y1="150" x2="132" y2="198" />
                <line x1="210" y1="150" x2="248" y2="62" />
              </g>

              <g className="hologram-orbits">
                <path d="M98 157c42-48 104-67 172-39 29 12 51 31 67 53" />
                <path d="M111 115c57-19 112-13 163 17 30 18 52 43 66 75" />
                <path d="M126 211c54 19 112 14 166-20 24-15 42-34 54-58" />
              </g>

              <circle className="hologram-core" cx="210" cy="150" r="28" />

              <g className="hologram-particles">
                <circle cx="110" cy="122" r="3" />
                <circle cx="306" cy="106" r="3" />
                <circle cx="326" cy="176" r="3" />
                <circle cx="160" cy="232" r="3" />
                <circle cx="132" cy="198" r="3" />
                <circle cx="248" cy="62" r="3" />
                <circle cx="173" cy="90" r="2.5" />
                <circle cx="282" cy="218" r="2.5" />
                <circle cx="92" cy="155" r="2.5" />
                <circle cx="348" cy="146" r="2.5" />
              </g>
            </svg>

            <div className="hologram-sparks" aria-hidden="true">
              <span />
              <span />
              <span />
              <span />
              <span />
              <span />
            </div>

            <div className="hologram-label">
              <strong>J.A.R.V.I.S</strong>
              <span>{isSending ? "Cognitive wavefront" : "Holographic standby"}</span>
            </div>
          </div>
        </section>
      </section>

      <section className="chat-panel" aria-label="JARVIS chat">
        <header className="chat-header">
          <div>
            <p className="eyebrow">Assistant Console</p>
            <h2>Conversation</h2>
          </div>
          <div className="model-pill">Qwen via Ollama</div>
        </header>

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
