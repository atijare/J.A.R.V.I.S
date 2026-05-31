import React from "react";
import { createRoot } from "react-dom/client";
import { Cpu, Send, Settings, Terminal } from "lucide-react";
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
          <div className={`jarvis-core ${isSending ? "thinking" : ""}`}>
            <div className="core-ring ring-outer" />
            <div className="core-ring ring-middle" />
            <div className="core-ring ring-inner" />
            <div className="core-scanner" />
            <div className="core-center">
              <Cpu size={32} />
              <strong>J.A.R.V.I.S</strong>
            </div>
          </div>

          <div className="telemetry-strip" aria-hidden="true">
            <span />
            <span />
            <span />
            <span />
            <span />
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
