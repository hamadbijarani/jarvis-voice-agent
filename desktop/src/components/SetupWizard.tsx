import { useEffect, useState } from "react";
import {
  onSetupDone,
  onSetupLine,
  resetSetupState,
  startSetup,
} from "../lib/tauri";

type Props = { onDone: () => void };

export default function SetupWizard({ onDone }: Props) {
  const [lines, setLines] = useState<string[]>([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    onSetupLine((line) => alive && setLines((prev) => [...prev, line]));
    onSetupDone(() => alive && setRunning(false));
    return () => {
      alive = false;
    };
  }, []);

  const run = async () => {
    try {
      setError("");
      setRunning(true);
      setLines(["Initialising setup agent (plan mode — nothing is applied automatically)…"]);
      await resetSetupState();
      await startSetup();
    } catch (e) {
      setError(String(e));
      setRunning(false);
    }
  };

  return (
    <main className="screen">
      <h1>System configuration</h1>
      <p className="hint">
        The setup agent inspects this machine and proposes a zero-cost English + Urdu
        configuration. It runs in plan mode: every install and file change is listed
        for your approval and is not applied until you confirm it.
      </p>

      <div className="card">
        <button onClick={run} disabled={running}>
          {running ? "Setup agent working…" : "Run AI setup"}
        </button>
        <div className="log" aria-live="polite">
          {lines.join("\n") || "Output from the setup agent will appear here."}
        </div>
        {error && <p className="hint" style={{ color: "#ff9b8a" }}>{error}</p>}
      </div>

      <div className="row">
        <button onClick={onDone} disabled={running}>
          Finish setup &amp; open JARVIS
        </button>
        <span className="hint">
          Later: apply proposed config files and install the computer-use MCP with one click.
        </span>
      </div>
    </main>
  );
}
