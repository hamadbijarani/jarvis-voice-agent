import { useEffect, useState } from "react";
import LoginScreen from "./components/LoginScreen";
import SetupWizard from "./components/SetupWizard";
import ChatPanel from "./components/ChatPanel";

type Stage = "login" | "setup" | "chat";

const STAGE_KEY = "jarvis.setup.stage";

export default function App() {
  const [stage, setStage] = useState<Stage>(() => {
    const saved = localStorage.getItem(STAGE_KEY);
    return saved === "setup" || saved === "chat" ? saved : "login";
  });

  useEffect(() => {
    localStorage.setItem(STAGE_KEY, stage);
  }, [stage]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="reactor" />
          <span>J.A.R.V.I.S.</span>
        </div>
        <span className="stage-label">first-run · {stage}</span>
      </header>

      {stage === "login" && <LoginScreen onDone={() => setStage("setup")} />}
      {stage === "setup" && <SetupWizard onDone={() => setStage("chat")} />}
      {stage === "chat" && <ChatPanel />}
    </div>
  );
}
