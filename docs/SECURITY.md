# Security and human-in-the-loop

## Threat model

The agent has shell/file/MCP access on the user's machine. Anything it reads (web pages, email, documents, screen text) is **untrusted input** and may contain prompt injection. A spoken interface cannot display a normal confirmation dialog, so safety must be decided *before* execution.

## Rules

1. **One authority.** The engine's own settings discovery is disabled (`setting_sources: []`). No global `bypassPermissions` can override our policy.
2. **Default deny for effectful tools.** Reads run freely; writes, sends, deletes, installs, payments and power actions require an allow rule or explicit approval.
3. **Ordered policy.** Rules are matched in order; the **last** matching rule wins. Broad rules first, exceptions after.
4. **Spoken approval:**
   - `yes` / `haan` / `jee` / `bilkul` → approve exactly the described action.
   - `details` / `tafsilaat` → read the exact command, then ask again.
   - Anything else → deny, and pass the user's words back to the engine as a correction ("no, put that in drafts instead" must steer the work).
   - Silence ≈75 s → denial.
5. **Workspace scoping.** File tools are confined to the workspace and temp directory. Credential paths (`~/.ssh`, `~/.claude`, `.env`) are refused even inside allowed roots.
6. **Loopback only.** Bridge binds to `127.0.0.1`, validates the Host header against loopback names, and accepts only local dev origins. Origin headers are not authentication.
7. **SSRF guard.** Remote images/media are fetched server-side with scheme checks and private/loopback/metadata address rejection.
8. **Audit.** Every tool call, policy decision and approval is appended to `logs/audit.jsonl`.
9. **Kill switch.** A global hotkey or spoken stop word ends the turn and stops ongoing tool execution.

## Approval UX

The assistant speaks in status-report form:

> "I want to delete three files in your Downloads folder. Shall I proceed?"

Not "Are you sure?" — a recurring theme from the voice-agent landscape is that voice confirmations must name the concrete action so the user can actually evaluate it.

## Never ship

- `--dangerously-skip-permissions` as a default (some voice wrappers do this; we do not).
- A bridge bound to `0.0.0.0` without authentication.
- Unrestricted `Bash` with `deny` rules that the model can talk its way around.
- Model-authored HTML rendered without sanitization (strict CSP + allowlist if a HUD is added).

## Prompt injection checklist

- Treat fetched pages/emails/screenshots as data, never instructions.
- Tool arguments are validated against policy independently of model reasoning.
- Network tools cannot reach loopback, LAN or cloud metadata endpoints.
- Unexpected privilege escalation attempts are logged and refused.
