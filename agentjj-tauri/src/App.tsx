import { useState } from "react";
import "./App.css";

type Phase = {
  id: number;
  name: string;
  status: "completed" | "active" | "pending";
  steps: string[];
};

type OutputLine = {
  time: string;
  message: string;
  type: "info" | "success" | "error" | "typing";
};

function App() {
  const [goal, setGoal] = useState("");
  const [description, setDescription] = useState("");
  const [provider, setProvider] = useState("gemini");
  const [theme, setTheme] = useState("dark");
  const [showProviderModal, setShowProviderModal] = useState(false);

  const phases: Phase[] = [
    { id: 1, name: "Phase 1: Environment Setup", status: "completed", steps: ["Create project structure", "Install dependencies"] },
    { id: 2, name: "Phase 2: Implementation", status: "active", steps: ["Create main.py", "Add logging module", "Implement core logic"] },
    { id: 3, name: "Phase 3: Testing", status: "pending", steps: ["Write unit tests", "Run integration tests"] },
  ];

  const outputs: OutputLine[] = [
    { time: "14:32:01", message: "Reading project structure...", type: "info" },
    { time: "14:32:03", message: "Creating src/main.py", type: "info" },
    { time: "14:32:05", message: "✓ File created successfully", type: "success" },
    { time: "14:32:07", message: "Writing logging module...", type: "typing" },
  ];

  const providers = [
    { id: "gemini", name: "Google Gemini", icon: "🔷", status: "connected" },
    { id: "openai", name: "OpenAI GPT-4", icon: "🟢", status: "available" },
    { id: "anthropic", name: "Anthropic Claude", icon: "🟠", status: "unavailable" },
    { id: "ollama", name: "Ollama (Local)", icon: "🏠", status: "available" },
  ];

  return (
    <div className={`app ${theme}`}>
      {/* Titlebar */}
      <div className="titlebar">
        <div className="titlebar-left">
          <span className="logo">🤖</span>
          <span className="title">AgentJJ</span>
          <span className="version">v2.0</span>
        </div>
        <div className="titlebar-center">
          <div className="provider-badge" onClick={() => setShowProviderModal(true)}>
            <span>{providers.find(p => p.id === provider)?.icon}</span>
            <span>{providers.find(p => p.id === provider)?.name}</span>
            <span className="status-dot connected"></span>
          </div>
        </div>
        <div className="titlebar-right">
          <button className="titlebar-btn" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
            {theme === "dark" ? "☀️" : "🌙"}
          </button>
          <button className="titlebar-btn minimize">─</button>
          <button className="titlebar-btn maximize">□</button>
          <button className="titlebar-btn close">✕</button>
        </div>
      </div>

      {/* Main Content */}
      <div className="main-content">
        {/* Sidebar */}
        <aside className="sidebar">
          <div className="sidebar-section">
            <h3>Navigation</h3>
            <button className="nav-btn active">
              <span className="nav-icon">🎯</span>
              <span>Goals</span>
            </button>
            <button className="nav-btn">
              <span className="nav-icon">📜</span>
              <span>History</span>
            </button>
            <button className="nav-btn">
              <span className="nav-icon">📊</span>
              <span>Statistics</span>
            </button>
          </div>
          <div className="sidebar-section">
            <h3>Settings</h3>
            <button className="nav-btn" onClick={() => setShowProviderModal(true)}>
              <span className="nav-icon">🔄</span>
              <span>Provider</span>
            </button>
            <button className="nav-btn">
              <span className="nav-icon">🎨</span>
              <span>Theme</span>
            </button>
          </div>
          <div className="sidebar-footer">
            <div className="connection-status">
              <span className="status-dot connected"></span>
              <span>All systems operational</span>
            </div>
          </div>
        </aside>

        {/* Main Panel */}
        <main className="main-panel">
          {/* Goal Input Card */}
          <div className="card glass">
            <div className="card-header">
              <h2>🎯 New Goal</h2>
              <span className="badge ready">Ready</span>
            </div>
            <div className="card-body">
              <div className="form-group">
                <label>Goal Title</label>
                <input
                  type="text"
                  className="input"
                  placeholder="What do you want to build?"
                  value={goal}
                  onChange={(e) => setGoal(e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Description</label>
                <textarea
                  className="input textarea"
                  placeholder="Describe your goal in detail..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </div>
              <div className="form-actions">
                <button className="btn btn-primary glow">
                  <span>🚀</span>
                  <span>Create Plan</span>
                </button>
              </div>
            </div>
          </div>

          {/* Execution Panel */}
          <div className="card glass">
            <div className="card-header">
              <h2>📊 Execution Progress</h2>
              <div className="progress-info">
                <span>Phase 2 of 3</span>
                <span className="progress-percent">67%</span>
              </div>
            </div>
            <div className="card-body">
              <div className="progress-bar">
                <div className="progress-fill" style={{ width: "67%" }}></div>
              </div>

              <div className="phases-list">
                {phases.map((phase) => (
                  <div key={phase.id} className={`phase-item ${phase.status}`}>
                    <div className="phase-header">
                      <span className="phase-icon">
                        {phase.status === "completed" && "✓"}
                        {phase.status === "active" && <span className="spinner">⟳</span>}
                        {phase.status === "pending" && "○"}
                      </span>
                      <span className="phase-name">{phase.name}</span>
                    </div>
                    {phase.status === "active" && (
                      <div className="phase-steps">
                        {phase.steps.map((step, idx) => (
                          <div key={idx} className="step-item">
                            <span className="step-bullet">•</span>
                            <span>{step}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              <div className="action-buttons">
                <button className="btn btn-success">✓ Approve</button>
                <button className="btn btn-warning">⏸ Pause</button>
                <button className="btn btn-danger">✕ Cancel</button>
              </div>
            </div>
          </div>
        </main>

        {/* Output Panel */}
        <aside className="output-panel">
          <div className="card glass">
            <div className="card-header">
              <h2>💬 Claude Output</h2>
              <button className="icon-btn">📋</button>
            </div>
            <div className="output-content">
              {outputs.map((line, idx) => (
                <div key={idx} className={`output-line ${line.type}`}>
                  <span className="timestamp">{line.time}</span>
                  <span className="message">
                    {line.message}
                    {line.type === "typing" && <span className="typing-dots">...</span>}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </aside>
      </div>

      {/* Status Bar */}
      <div className="statusbar">
        <div className="status-left">
          <span className="status-item">
            <span className="status-dot connected"></span>
            Gemini Connected
          </span>
          <span className="status-item">
            <span className="status-dot connected"></span>
            Claude Ready
          </span>
        </div>
        <div className="status-right">
          <span className="status-item">Ctrl+G: New Goal</span>
          <span className="status-item">Ctrl+T: Theme</span>
          <span className="status-item">F1: Help</span>
        </div>
      </div>

      {/* Provider Modal */}
      {showProviderModal && (
        <div className="modal-overlay" onClick={() => setShowProviderModal(false)}>
          <div className="modal glass" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>🔄 Select AI Provider</h2>
              <button className="close-btn" onClick={() => setShowProviderModal(false)}>✕</button>
            </div>
            <div className="modal-body">
              {providers.map((p) => (
                <button
                  key={p.id}
                  className={`provider-option ${provider === p.id ? "selected" : ""} ${p.status}`}
                  onClick={() => { setProvider(p.id); setShowProviderModal(false); }}
                  disabled={p.status === "unavailable"}
                >
                  <span className="provider-icon">{p.icon}</span>
                  <div className="provider-info">
                    <span className="provider-name">{p.name}</span>
                    <span className="provider-status">
                      {p.status === "connected" && "● Connected"}
                      {p.status === "available" && "○ Available"}
                      {p.status === "unavailable" && "✕ API Key Required"}
                    </span>
                  </div>
                  {provider === p.id && <span className="check">✓</span>}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
