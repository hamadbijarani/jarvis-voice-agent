import { useEffect, useState } from "react";
import LoginScreen from "./components/LoginScreen";
import SetupWizard from "./components/SetupWizard";
import ChatPanel from "./components/ChatPanel";
import { defaultAgent } from "./lib/tauri";

type Stage = "login" | "setup" | "chat";

const STAGE_KEY = "jarvis.setup.stage";
const AGENT_KEY = "jarvis.agent";

export default function App() {
  const [stage, setStage] = useState<Stage>(() => {
    const saved = localStorage.getItem(STAGE_KEY);
    return saved === "setup" || saved === "chat" ? saved : "login";
  });
  const [agentId, setAgentId] = useState<string>(
    () => localStorage.getItem(AGENT_KEY) || "claude_code",
  );

  useEffect(() => {
    localStorage.setItem(STAGE_KEY, stage);
  }, [stage]);

  useEffect(() => {
    localStorage.setItem(AGENT_KEY, agentId);
  }, [agentId]);

  useEffect(() => {
    defaultAgent()
      .then((id) => setAgentId((current) => current || id))
      .catch(() => undefined);
  }, []);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="reactor" />
          <span>J.A.R.V.I.S.</span>
        </div>
        <span className="stage-label">
          agent: {agentId} · {stage}
        </span>
      </header>

      {stage === "login" && (
        <LoginScreen
          agentId={agentId}
          onAgentChange={setAgentId}
          onDone={() => setStage("setup")}
        />
      )}
      {stage === "setup" && (
        <SetupWizard agentId={agentId} onDone={() => setStage("chat")} />
      )}
      {stage === "chat" && <ChatPanel />}
    </div>
  );
}
