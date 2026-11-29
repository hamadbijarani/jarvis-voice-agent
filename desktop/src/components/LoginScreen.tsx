import { useEffect, useState } from "react";
import { detectClis, getPlatform, openLoginTerminal } from "../lib/tauri";

type Props = { onDone: () => void };

export default function LoginScreen({ onDone }: Props) {
  const [platform, setPlatform] = useState("detecting…");
  const [clis, setClis] = useState<Record<string, boolean>>({});
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([getPlatform(), detectClis()])
      .then(([p, c]) => {
        setPlatform(p);
        setClis(c);
      })
      .catch((e) => setError(String(e)));
  }, []);

  const login = async () => {
    try {
      setError("");
      await openLoginTerminal();
    } catch (e) {
      setError(String(e));
    }
  };

  return (
    <main className="screen">
      <h1>Good evening. Let's establish a link.</h1>
      <p className="hint">
        JARVIS runs locally. Sign in with the coding agent you already use — no
        separate account, no API key required for the free-first setup. Interactive
        login happens in a real terminal, not in this window.
      </p>

      <div className="card">
        <div className="row">
          <span className="pill">platform: {platform}</span>
          {Object.entries(clis).map(([name, found]) => (
            <span key={name} className={`pill ${found ? "ok" : "missing"}`}>
              {name}: {found ? "found" : "missing"}
            </span>
          ))}
        </div>

        <div className="row">
          <button onClick={login} disabled={!clis.claude}>
            Open terminal &amp; log in with Claude Code
          </button>
          <button onClick={onDone}>I'm logged in — continue to setup</button>
        </div>

        {!clis.claude && (
          <p className="hint">
            Install Claude Code first (<code>npm install -g @anthropic-ai/claude-code</code>),
            then reopen this window. OpenCode is also supported in a later setup step.
          </p>
        )}
        {error && <p className="hint" style={{ color: "#ff9b8a" }}>{error}</p>}
      </div>
    </main>
  );
}
