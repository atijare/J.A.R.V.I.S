import React from "react";
import { createRoot } from "react-dom/client";
import {
  BrainCircuit,
  Cpu,
  Database,
  Folder,
  FolderPlus,
  Mic,
  MicOff,
  MessageSquare,
  Plus,
  RadioTower,
  Send,
  Settings,
  Terminal,
  Trash2,
  Volume2,
} from "lucide-react";
import "./styles.css";
import AuthGate from "./AuthGate";
import { authenticatedFetch } from "./supabase";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const SpeechRecognition =
  typeof window === "undefined"
    ? null
    : window.SpeechRecognition || window.webkitSpeechRecognition || null;

const INITIAL_MESSAGES = [
  {
    role: "assistant",
    content: "J.A.R.V.I.S is online. How can I help?",
  },
];

const HOLOGRAM_NODES = [
  [74, 142, 2.4],
  [86, 106, 1.7],
  [101, 199, 2.1],
  [119, 81, 1.8],
  [128, 166, 3],
  [151, 115, 2.3],
  [168, 226, 2.2],
  [184, 83, 1.9],
  [204, 146, 3.4],
  [226, 63, 2.2],
  [244, 116, 2.6],
  [264, 204, 2.4],
  [281, 88, 1.8],
  [304, 150, 3.2],
  [323, 105, 2],
  [338, 188, 2.3],
  [360, 136, 1.9],
  [372, 216, 1.6],
];

const HOLOGRAM_LINKS = [
  [74, 142, 204, 146],
  [101, 199, 204, 146],
  [128, 166, 244, 116],
  [151, 115, 304, 150],
  [168, 226, 264, 204],
  [184, 83, 304, 150],
  [204, 146, 338, 188],
  [226, 63, 323, 105],
  [244, 116, 360, 136],
  [281, 88, 338, 188],
];

const SYSTEM_STATUS = [
  ["Model", "Qwen local"],
  ["Memory", "Active"],
  ["Tools", "Registry"],
];

function App({ user }) {
  const requestController = React.useRef(null);
  if (!requestController.current) requestController.current = new AbortController();
  const apiFetch = (url, options) => authenticatedFetch(url, options, user.id, requestController.current.signal);
  React.useEffect(() => () => requestController.current.abort(), []);
  const [messages, setMessages] = React.useState(INITIAL_MESSAGES);
  const [projects, setProjects] = React.useState([]);
  const [projectId, setProjectId] = React.useState(null);
  const [conversations, setConversations] = React.useState([]);
  const [conversationId, setConversationId] = React.useState(null);
  const [isLoadingHistory, setIsLoadingHistory] = React.useState(true);
  const [input, setInput] = React.useState("");
  const [isSending, setIsSending] = React.useState(false);
  const [isListening, setIsListening] = React.useState(false);
  const [voiceNotice, setVoiceNotice] = React.useState("");
  const messageListRef = React.useRef(null);
  const recognitionRef = React.useRef(null);
  const projectIdRef = React.useRef(null);
  const conversationIdRef = React.useRef(null);
  const isSendingRef = React.useRef(false);
  const shouldSpeakNextResponseRef = React.useRef(false);
  const isVoiceSupported =
    Boolean(SpeechRecognition) && "speechSynthesis" in window;

  React.useEffect(() => {
    messageListRef.current?.scrollTo({
      top: messageListRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, isSending]);

  React.useEffect(() => {
    loadInitialConversation();
  }, []);

  React.useEffect(() => {
    if (!SpeechRecognition) {
      return undefined;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    recognition.onstart = () => {
      setIsListening(true);
      setVoiceNotice("Listening...");
    };

    recognition.onresult = (event) => {
      let transcript = "";

      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        transcript += event.results[index][0].transcript;
      }

      setInput(transcript.trim());

      const latestResult = event.results[event.results.length - 1];
      if (latestResult?.isFinal) {
        const finalTranscript = transcript.trim();
        setVoiceNotice(finalTranscript ? "Voice captured" : "");

        if (finalTranscript) {
          submitMessage(finalTranscript, { speakResponse: true });
        }
      }
    };

    recognition.onerror = (event) => {
      setIsListening(false);
      setVoiceNotice(
        event.error === "not-allowed"
          ? "Microphone permission is blocked"
          : "Voice input stopped"
      );
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;

    return () => {
      recognition.stop();
      window.speechSynthesis?.cancel();
    };
  }, []);

  async function submitMessage(messageText, options = {}) {
    const message = messageText.trim();

    if (!message || isSendingRef.current) {
      return;
    }

    const requestConversationId = conversationIdRef.current;
    const requestProjectId = projectIdRef.current;
    shouldSpeakNextResponseRef.current = Boolean(options.speakResponse);
    isSendingRef.current = true;

    setMessages((currentMessages) => [
      ...currentMessages,
      {
        role: "user",
        content: message,
      },
    ]);
    setInput("");
    setIsSending(true);
    setVoiceNotice(options.speakResponse ? "Processing voice command" : "");

    try {
      const response = await apiFetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message,
          conversation_id: requestConversationId,
          project_id: requestProjectId,
        }),
      });

      if (!response.ok) {
        throw new Error(`Backend returned ${response.status}`);
      }

      const data = await response.json();
      const jarvisResponse = data.jarvis_response;

      conversationIdRef.current = data.conversation_id;
      projectIdRef.current = data.project_id;
      setConversationId(data.conversation_id);
      setProjectId(data.project_id);

      setMessages((currentMessages) => [
        ...currentMessages,
        {
          role: "assistant",
          content: jarvisResponse,
        },
      ]);

      if (shouldSpeakNextResponseRef.current) {
        speakResponse(jarvisResponse);
      }

      await refreshConversations();
    } catch (error) {
      if (error.name === "AbortError") return;
      const fallbackResponse = error.message === "Failed to fetch"
        ? "I could not reach the backend. Please make sure FastAPI is running on port 8000."
        : error.message;

      setMessages((currentMessages) => [
        ...currentMessages,
        {
          role: "assistant",
          content: fallbackResponse,
        },
      ]);

      if (shouldSpeakNextResponseRef.current) {
        speakResponse(fallbackResponse);
      }
    } finally {
      isSendingRef.current = false;
      setIsSending(false);
      shouldSpeakNextResponseRef.current = false;
    }
  }

  async function loadInitialConversation() {
    try {
      const [conversationResponse, projectResponse] = await Promise.all([
        apiFetch(`${API_BASE_URL}/conversations`),
        apiFetch(`${API_BASE_URL}/projects`),
      ]);

      if (!conversationResponse.ok || !projectResponse.ok) {
        throw new Error("Backend could not load workspace history");
      }

      const data = await conversationResponse.json();
      const projectData = await projectResponse.json();
      const availableConversations = data.conversations || [];
      setConversations(availableConversations);
      setProjects(projectData.projects || []);

      if (availableConversations.length > 0) {
        await loadConversation(availableConversations[0].id);
      }
    } catch (error) {
      if (error.name !== "AbortError") setVoiceNotice(error.message || "Conversation history is unavailable");
    } finally {
      setIsLoadingHistory(false);
    }
  }

  async function refreshConversations() {
    try {
      const [conversationResponse, projectResponse] = await Promise.all([
        apiFetch(`${API_BASE_URL}/conversations`),
        apiFetch(`${API_BASE_URL}/projects`),
      ]);

      if (!conversationResponse.ok || !projectResponse.ok) {
        return;
      }

      const data = await conversationResponse.json();
      const projectData = await projectResponse.json();
      setConversations(data.conversations || []);
      setProjects(projectData.projects || []);
    } catch (error) {
      // A failed refresh should not interrupt an otherwise successful chat.
    }
  }

  async function loadConversation(id) {
    if (isSendingRef.current || id === conversationIdRef.current) {
      return;
    }

    setIsLoadingHistory(true);

    try {
      const response = await apiFetch(`${API_BASE_URL}/conversations/${id}`);

      if (!response.ok) {
        throw new Error(`Backend returned ${response.status}`);
      }

      const data = await response.json();
      projectIdRef.current = data.project_id;
      conversationIdRef.current = data.id;
      setProjectId(data.project_id);
      setConversationId(data.id);
      setMessages(data.messages.length > 0 ? data.messages : INITIAL_MESSAGES);
      setInput("");
    } catch (error) {
      setVoiceNotice("Could not open that conversation");
    } finally {
      setIsLoadingHistory(false);
    }
  }

  function startNewConversation() {
    if (isSendingRef.current) {
      return;
    }

    conversationIdRef.current = null;
    setConversationId(null);
    setMessages(INITIAL_MESSAGES);
    setInput("");
    setVoiceNotice("");
  }

  function selectProject(id) {
    if (isSendingRef.current) {
      return;
    }

    projectIdRef.current = id;
    conversationIdRef.current = null;
    setProjectId(id);
    setConversationId(null);

    const latestConversation = conversations.find(
      (conversation) => conversation.project_id === id
    );

    if (latestConversation) {
      loadConversation(latestConversation.id);
    } else {
      setMessages(INITIAL_MESSAGES);
      setInput("");
    }
  }

  async function createProject() {
    if (isSendingRef.current) {
      return;
    }

    const name = window.prompt("Project name");

    if (!name?.trim()) {
      return;
    }

    try {
      const response = await apiFetch(`${API_BASE_URL}/projects`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ name: name.trim() }),
      });

      if (!response.ok) {
        throw new Error(`Backend returned ${response.status}`);
      }

      const project = await response.json();
      projectIdRef.current = project.id;
      conversationIdRef.current = null;
      setProjectId(project.id);
      setConversationId(null);
      setProjects((currentProjects) => [project, ...currentProjects]);
      setMessages(INITIAL_MESSAGES);
      setInput("");
      setVoiceNotice("");
    } catch (error) {
      setVoiceNotice("Could not create that project");
    }
  }

  async function deleteProject(event, id) {
    event.stopPropagation();

    if (
      isSendingRef.current ||
      !window.confirm("Delete this project and all of its conversations?")
    ) {
      return;
    }

    try {
      const response = await apiFetch(`${API_BASE_URL}/projects/${id}`, {
        method: "DELETE",
      });

      if (!response.ok) {
        throw new Error(`Backend returned ${response.status}`);
      }

      setProjects((currentProjects) =>
        currentProjects.filter((project) => project.id !== id)
      );
      setConversations((currentConversations) =>
        currentConversations.filter((conversation) => conversation.project_id !== id)
      );

      if (projectIdRef.current === id) {
        selectProject(null);
      }
    } catch (error) {
      setVoiceNotice("Could not delete that project");
    }
  }

  async function deleteConversation(event, id) {
    event.stopPropagation();

    if (isSendingRef.current || !window.confirm("Delete this conversation?")) {
      return;
    }

    try {
      const response = await apiFetch(`${API_BASE_URL}/conversations/${id}`, {
        method: "DELETE",
      });

      if (!response.ok) {
        throw new Error(`Backend returned ${response.status}`);
      }

      const remainingConversations = conversations.filter(
        (conversation) => conversation.id !== id
      );
      setConversations(remainingConversations);

      if (conversationIdRef.current === id) {
        const nextConversation = remainingConversations.find(
          (conversation) => conversation.project_id === projectIdRef.current
        );

        if (nextConversation) {
          conversationIdRef.current = null;
          await loadConversation(nextConversation.id);
        } else {
          startNewConversation();
        }
      }
    } catch (error) {
      setVoiceNotice("Could not delete that conversation");
    }
  }

  function sendMessage(event) {
    event.preventDefault();
    submitMessage(input);
  }

  function toggleVoiceInput() {
    if (!SpeechRecognition) {
      setVoiceNotice("Voice input is not supported in this browser");
      return;
    }

    if (isListening) {
      recognitionRef.current?.stop();
      return;
    }

    window.speechSynthesis?.cancel();
    setVoiceNotice("Starting microphone");
    recognitionRef.current?.start();
  }

  function speakResponse(response) {
    if (!("speechSynthesis" in window)) {
      setVoiceNotice("Voice playback is not supported in this browser");
      return;
    }

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(response);
    utterance.rate = 0.96;
    utterance.pitch = 0.82;
    utterance.volume = 1;
    utterance.onstart = () => setVoiceNotice("Speaking response");
    utterance.onend = () => setVoiceNotice("");
    utterance.onerror = () => setVoiceNotice("Voice playback stopped");

    window.speechSynthesis.speak(utterance);
  }

  const visibleConversations = conversations.filter(
    (conversation) => conversation.project_id === projectId
  );
  const activeProject = projects.find((project) => project.id === projectId);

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
          <button className="nav-item active" onClick={startNewConversation} type="button" title="New chat">
            <Terminal size={18} />
            <span>New chat</span>
            <Plus className="nav-action-icon" size={16} />
          </button>
          <button className="nav-item" type="button" title="Settings">
            <Settings size={18} />
            <span>Settings</span>
          </button>
        </nav>

        <div className="project-section">
          <div className="section-heading">
            <p className="section-label">Projects</p>
            <button
              aria-label="Create project"
              className="create-project"
              onClick={createProject}
              title="Create project"
              type="button"
            >
              <FolderPlus size={16} />
            </button>
          </div>
          <div className="project-list">
            <button
              className={`general-project ${projectId === null ? "active" : ""}`}
              disabled={isSending}
              onClick={() => selectProject(null)}
              type="button"
            >
              <Folder size={15} />
              <span>General</span>
            </button>
            {projects.map((project) => (
              <div
                className={`project-item ${project.id === projectId ? "active" : ""}`}
                key={project.id}
              >
                <button
                  className="project-open"
                  disabled={isSending}
                  onClick={() => selectProject(project.id)}
                  title={project.name}
                  type="button"
                >
                  <Folder size={15} />
                  <span>{project.name}</span>
                  <small>{project.conversation_count ?? 0}</small>
                </button>
                <button
                  aria-label="Delete project"
                  className="delete-project"
                  disabled={isSending}
                  onClick={(event) => deleteProject(event, project.id)}
                  title="Delete project"
                  type="button"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="conversation-section">
          <p className="section-label">
            {activeProject ? `${activeProject.name} chats` : "General chats"}
          </p>
          <div className="conversation-list">
            {visibleConversations.map((conversation) => (
              <div
                className={`conversation-item ${conversation.id === conversationId ? "active" : ""}`}
                key={conversation.id}
              >
                <button
                  className="conversation-open"
                  disabled={isSending}
                  onClick={() => loadConversation(conversation.id)}
                  title={conversation.title}
                  type="button"
                >
                  <MessageSquare size={15} />
                  <span>{conversation.title}</span>
                </button>
                <button
                  aria-label="Delete conversation"
                  className="delete-conversation"
                  disabled={isSending}
                  onClick={(event) => deleteConversation(event, conversation.id)}
                  title="Delete conversation"
                  type="button"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
            {!isLoadingHistory && visibleConversations.length === 0 ? (
              <p className="empty-conversations">Your chats will appear here.</p>
            ) : null}
          </div>
        </div>

        <div className="sidebar-section neural-systems">
          <p className="section-label">Neural Systems</p>
          <div className="system-list">
            <div className="system-row">
              <BrainCircuit size={16} />
              <span>Reasoning Core</span>
            </div>
            <div className="system-row">
              <Database size={16} />
              <span>Account Memory</span>
            </div>
            <div className="system-row">
              <RadioTower size={16} />
              <span>Tool Router</span>
            </div>
          </div>
        </div>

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
          <div className="stage-copy">
            <p className="eyebrow">Neural Interface</p>
            <h2>J.A.R.V.I.S Core</h2>
            <div className="core-status-grid">
              {SYSTEM_STATUS.map(([label, value]) => (
                <div className="core-status" key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </div>
              ))}
            </div>
          </div>

          <div className={`hologram-display ${isSending ? "thinking" : ""}`}>
            <svg
              aria-hidden="true"
              className="hologram-visual"
              viewBox="0 0 460 320"
            >
              <defs>
                <radialGradient id="hologramCore" cx="47%" cy="48%" r="58%">
                  <stop offset="0%" stopColor="#fff7bf" stopOpacity="1" />
                  <stop offset="22%" stopColor="#facc15" stopOpacity="0.92" />
                  <stop offset="58%" stopColor="#f97316" stopOpacity="0.34" />
                  <stop offset="100%" stopColor="#7c2d12" stopOpacity="0" />
                </radialGradient>
                <radialGradient id="sphereWash" cx="47%" cy="50%" r="58%">
                  <stop offset="0%" stopColor="#fbbf24" stopOpacity="0.16" />
                  <stop offset="55%" stopColor="#f59e0b" stopOpacity="0.08" />
                  <stop offset="100%" stopColor="#f59e0b" stopOpacity="0" />
                </radialGradient>
                <filter id="hologramGlow" x="-40%" y="-40%" width="180%" height="180%">
                  <feGaussianBlur stdDeviation="4" result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
                <filter id="hotGlow" x="-80%" y="-80%" width="260%" height="260%">
                  <feGaussianBlur stdDeviation="9" result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
              </defs>

              <g className="hologram-backdrop">
                <path d="M10 208c88-72 182-96 282-74 64 14 116 45 158 91" />
                <path d="M36 83c67 8 126 0 176-24 50-23 114-24 190 0" />
                <path d="M18 247c77-19 142-18 196 4 75 30 151 26 228-12" />
              </g>

              <g className="hologram-shell" filter="url(#hologramGlow)">
                <circle cx="226" cy="156" r="122" />
                <circle cx="226" cy="156" r="94" />
                <ellipse cx="226" cy="156" rx="164" ry="50" />
                <ellipse cx="226" cy="156" rx="54" ry="136" />
                <ellipse cx="226" cy="156" rx="142" ry="82" transform="rotate(-31 226 156)" />
                <ellipse cx="226" cy="156" rx="142" ry="82" transform="rotate(30 226 156)" />
                <path d="M105 159c40-68 116-97 202-68 37 13 67 37 91 71" />
                <path d="M95 188c62-28 122-28 181 0 38 18 73 19 106 2" />
              </g>

              <circle className="hologram-sphere-wash" cx="226" cy="156" r="128" />

              <g className="hologram-spokes">
                <line x1="204" y1="146" x2="74" y2="142" />
                <line x1="204" y1="146" x2="128" y2="166" />
                <line x1="204" y1="146" x2="151" y2="115" />
                <line x1="204" y1="146" x2="226" y2="63" />
                <line x1="204" y1="146" x2="304" y2="150" />
                <line x1="204" y1="146" x2="338" y2="188" />
                <line x1="204" y1="146" x2="168" y2="226" />
                <line x1="204" y1="146" x2="360" y2="136" />
              </g>

              <g className="hologram-orbits">
                <path d="M60 169c55-65 137-91 228-54 47 19 84 52 112 96" />
                <path d="M74 113c76-35 151-31 224 13 47 28 79 67 96 118" />
                <path d="M84 237c74 29 150 22 225-23 36-22 63-50 80-85" />
                <path d="M89 91c35 86 93 137 176 152 49 9 92-2 130-33" />
                <path d="M96 251c20-68 62-119 126-153 42-22 89-31 142-25" />
              </g>

              <g className="hologram-links">
                {HOLOGRAM_LINKS.map(([x1, y1, x2, y2]) => (
                  <line key={`${x1}-${y1}-${x2}-${y2}`} x1={x1} y1={y1} x2={x2} y2={y2} />
                ))}
              </g>

              <g className="hologram-energy">
                <path d="M58 190c47-52 97-76 151-72 48 4 84 28 109 73" />
                <path d="M99 118c37 34 78 47 122 39 33-7 63-23 90-50" />
                <path d="M82 221c80-14 143-6 189 24 36 23 76 22 120-3" />
                <path d="M125 70c35 54 67 83 98 87 44 7 84-29 120-106" />
              </g>

              <circle className="hologram-core" cx="204" cy="146" r="31" />
              <circle className="hologram-hotspot" cx="204" cy="146" r="9" />

              <g className="hologram-particles">
                {HOLOGRAM_NODES.map(([cx, cy, r]) => (
                  <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r={r} />
                ))}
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

          <div className="telemetry-panel" aria-label="System telemetry">
            <div>
              <Cpu size={16} />
              <span>Tool registry online</span>
            </div>
            <div>
              <RadioTower size={16} />
              <span>Backend 127.0.0.1:8000</span>
            </div>
          </div>
        </section>
      </section>

      <section className="chat-panel" aria-label="JARVIS chat">
        <header className="chat-header">
          <div>
            <p className="eyebrow">Assistant Console</p>
            <h2>{activeProject?.name || "Conversation"}</h2>
          </div>
          <div className="chat-badges">
            <div className="model-pill">Qwen via Ollama</div>
            <div className={`voice-pill ${isVoiceSupported ? "ready" : "unsupported"}`}>
              <Volume2 size={14} />
              <span>{isVoiceSupported ? "Voice ready" : "Voice unavailable"}</span>
            </div>
          </div>
        </header>

        <div className="message-list" ref={messageListRef}>
          {isLoadingHistory ? (
            <article className="message assistant pending">
              <div className="message-author">J.A.R.V.I.S</div>
              <p>Loading conversation...</p>
            </article>
          ) : null}

          {!isLoadingHistory ? messages.map((message, index) => (
            <article
              className={`message ${message.role}`}
              key={`${message.role}-${index}`}
            >
              <div className="message-author">
                {message.role === "assistant" ? "J.A.R.V.I.S" : "You"}
              </div>
              <p>{message.content}</p>
            </article>
          )) : null}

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
            placeholder={isListening ? "Listening..." : "Message J.A.R.V.I.S"}
            value={input}
          />
          <button
            aria-label={isListening ? "Stop voice input" : "Start voice input"}
            className={`voice-button ${isListening ? "listening" : ""}`}
            disabled={isSending}
            onClick={toggleVoiceInput}
            title={isListening ? "Stop voice input" : "Start voice input"}
            type="button"
          >
            {isListening ? <MicOff size={18} /> : <Mic size={18} />}
          </button>
          <button aria-label="Send message" disabled={isSending} type="submit">
            <Send size={18} />
          </button>
          {voiceNotice ? <p className="voice-notice">{voiceNotice}</p> : null}
        </form>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<AuthGate><App /></AuthGate>);
