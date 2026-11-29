const BASE = "http://127.0.0.1:8787";

export type Language = "en" | "ur";

export async function health(): Promise<{ ok: boolean; languages: string[] }> {
  const response = await fetch(`${BASE}/health`);
  if (!response.ok) throw new Error(`Bridge health failed: ${response.status}`);
  return response.json();
}

export async function sendMessage(
  text: string,
  language: Language,
): Promise<{ text: string; spoken: string; requires_approval: boolean }> {
  const response = await fetch(`${BASE}/message`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Origin: window.location.origin },
    body: JSON.stringify({ text, language }),
  });
  if (!response.ok) throw new Error(`Message failed: ${response.status}`);
  return response.json();
}

export async function speak(text: string, language: Language): Promise<void> {
  const response = await fetch(`${BASE}/speak`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Origin: window.location.origin },
    body: JSON.stringify({ text, language }),
  });
  if (!response.ok) throw new Error(`Speech failed: ${response.status}`);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const audio = new Audio(url);
  await audio.play();
  URL.revokeObjectURL(url);
}
