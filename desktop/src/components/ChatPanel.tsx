import { useEffect, useState } from "react";
import { health, sendMessage, speak, type Language } from "../lib/bridge";

export default function ChatPanel() {
  const [text, setText] = useState("");
  const [language, setLanguage] = useState<Language>("en");
  const [reply, setReply] = useState("");
  const [status, setStatus] = useState("checking bridge…");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    health()
      .then((h) => setStatus(h.ok ? `online · ${h.languages.join(" + ")}` : "offline"))
      .catch((e) => setStatus(`offline (${String(e)})`));
  }, []);

  const submit = async () => {
    if (!text.trim() || busy) return;
    setBusy(true);
    try {
      const result = await sendMessage(text, language);
      setReply(result.spoken || result.text);
      if (result.spoken) await speak(result.spoken, language);
    } catch (e) {
      setReply(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="screen">
      <h1>All systems online, sir.</h1>
      <p className="hint">Bridge: {status}. Autonomy and cost settings are in config/jarvis.json.</p>

      <div className="card">
        <div className="row">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value as Language)}
            style={{ width: 140 }}
          >
            <option value="en">English</option>
            <option value="ur">اردو</option>
          </select>
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()}
            placeholder={language === "ur" ? "jarvis se baat karein…" : "Speak or type a command…"}
          />
          <button onClick={submit} disabled={busy}>
            {busy ? "Working…" : "Send"}
          </button>
        </div>
        <div className="log">{reply || "No reply yet."}</div>
      </div>
    </main>
  );
}
