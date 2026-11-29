import { useEffect, useState } from "react";
import {
  getPlatform,
  listAgents,
  openLoginTerminal,
  type AgentInfo,
} from "../lib/tauri";

type Props = {
  agentId: string;
  onAgentChange: (id: string) => void;
  onDone: () => void;
};

export default function LoginScreen({ agentId, onAgentChange, onDone }: Props) {
  const [platform, setPlatform] = useState("detecting…");
  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([getPlatform(), listAgents()])
      .then(([p, list]) => {
        setPlatform(p);
        setAgents(list);
      })
      .catch((e) => setError(String(e)));
  }, []);

  const selected = agents.find((a) => a.id === agentId);

  const login = async () => {
    try {
      setError("");
      await openLoginTerminal(agentId);
    } catch (e) {
      setError(String(e));
    }
  };

  return (
    <main className="screen">
      <h1>Good evening. Choose your brain.</h1>
      <p className="hint">
        JARVIS wraps whichever coding agent you already use. Pick one, sign in
        in a real terminal, then let the setup agent configure this machine.
        No separate account and no API key are required for the free-first path.
      </p>

      <div className="card">
        <div className="row">
          <span className="pill">platform: {platform}</span>
          <select
            value={agentId}
            onChange={(e) => onAgentChange(e.target.value)}
            style={{ width: 240 }}
          >
            {agents.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
                {a.detected ? "" : " (not installed)"}
              </option>
            ))}
          </select>
          {selected && (
            <span className={`pill ${selected.detected ? "ok" : "missing"}`}>
              {selected.binary}
            </span>
          )}
        </div>

        {selected && (
          <p className="hint">
            {selected.login_hint}
            {selected.acp ? " · ACP available" : ""}
          </p>
        )}

        <div className="row">
          <button onClick={login} disabled={!selected?.detected}>
            Open terminal &amp; log in
          </button>
          <button onClick={onDone}>I'm logged in — continue to setup</button>
        </div>

        <p className="hint">
          Supported: Claude Code, OpenCode, Codex CLI, Gemini CLI, Hermes, Goose —
          or add any CLI in <code>config/agents.example.json</code>.
        </p>
        {error && <p className="hint" style={{ color: "#ff9b8a" }}>{error}</p>}
      </div>
    </main>
  );
}
