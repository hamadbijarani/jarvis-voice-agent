//! Tauri 2 core for JARVIS — provider-neutral by design.
//!
//! The frontend never gets raw shell access: it calls narrow commands.
//! The selected agent CLI can be Claude Code, OpenCode, Codex, Gemini CLI or
//! any other CLI added to `config/agents.example.json`. Authentication always
//! happens in a real terminal, never inside the WebView. Computer use is an
//! MCP concern, not a crate concern.

use std::{process::Command, sync::Mutex};

use serde::Deserialize;
use tauri::{Emitter, State};

const SETUP_PROMPT: &str = include_str!("../../../config/setup-prompt.md");
const AGENTS_JSON: &str = include_str!("../../../config/agents.example.json");

#[derive(Debug, Clone, Deserialize)]
struct Agent {
    id: String,
    name: String,
    binary: String,
    #[serde(default)]
    login: Vec<String>,
    #[serde(default)]
    status: Vec<String>,
    #[serde(default)]
    headless: Vec<String>,
    #[serde(default)]
    acp: Vec<String>,
    #[serde(default)]
    login_hint: String,
}

#[derive(Debug, Deserialize)]
struct AgentRegistry {
    default: String,
    agents: Vec<Agent>,
}

#[derive(Default)]
struct SetupState {
    running: Mutex<bool>,
}

fn registry() -> AgentRegistry {
    serde_json::from_str(AGENTS_JSON).expect("invalid agent registry")
}

fn find_agent(id: &str) -> Result<Agent, String> {
    registry()
        .agents
        .into_iter()
        .find(|a| a.id == id)
        .ok_or_else(|| format!("Unknown agent: {id}"))
}

fn binary_exists(binary: &str) -> bool {
    let finder = if cfg!(windows) { "where" } else { "which" };
    Command::new(finder)
        .arg(binary)
        .output()
        .map(|o| o.status.success())
        .unwrap_or(false)
}

fn spawn_in_terminal(binary: &str, args: &[String]) -> Result<(), String> {
    if cfg!(target_os = "windows") {
        let mut line = binary.to_string();
        for arg in args {
            line.push(' ');
            line.push_str(arg);
        }
        Command::new("cmd")
            .args(["/C", "start", "", &line])
            .spawn()
            .map_err(|e| e.to_string())?;
    } else if cfg!(target_os = "macos") {
        let line = format!("{} {}", binary, args.join(" "))
            .replace('\\', "\\\\")
            .replace('"', "\\\"");
        let script = format!("tell application \"Terminal\" to do script \"{line}\"");
        Command::new("osascript")
            .args(["-e", &script])
            .spawn()
            .map_err(|e| e.to_string())?;
    } else {
        let candidates: [(&str, &[&str]); 4] = [
            ("x-terminal-emulator", &["-e"]),
            ("gnome-terminal", &["--"]),
            ("konsole", &["-e"]),
            ("xfce4-terminal", &["-e"]),
        ];
        let mut started = false;
        for (emulator, prefix) in candidates {
            let mut cmd = Command::new(emulator);
            cmd.args(prefix).arg(binary).args(args);
            if cmd.spawn().is_ok() {
                started = true;
                break;
            }
        }
        if !started {
            return Err("No terminal emulator found; run the login command manually".into());
        }
    }
    Ok(())
}

#[tauri::command]
fn platform() -> String {
    std::env::consts::OS.to_string()
}

#[tauri::command]
fn bridge_url() -> String {
    "http://127.0.0.1:8787".to_string()
}

#[tauri::command]
fn list_agents() -> Vec<serde_json::Value> {
    registry()
        .agents
        .into_iter()
        .map(|a| {
            serde_json::json!({
                "id": a.id,
                "name": a.name,
                "binary": a.binary,
                "detected": binary_exists(&a.binary),
                "login": a.login,
                "status": a.status,
                "login_hint": a.login_hint,
                "acp": !a.acp.is_empty(),
            })
        })
        .collect()
}

#[tauri::command]
fn default_agent() -> String {
    registry().default
}

#[tauri::command]
fn open_login_terminal(agent_id: String) -> Result<(), String> {
    let agent = find_agent(&agent_id)?;
    if agent.login.is_empty() {
        // Agents such as Gemini CLI authenticate inside their own TUI.
        return spawn_in_terminal(&agent.binary, &[]);
    }
    spawn_in_terminal(&agent.binary, &agent.login)
}

/// Run first-run setup with the selected agent's headless mode. Every output
/// line is streamed to the UI. The agent runs in plan mode and never applies
/// changes itself.
#[tauri::command]
async fn start_setup(
    app: tauri::AppHandle,
    state: State<'_, SetupState>,
    agent_id: String,
) -> Result<(), String> {
    {
        let mut running = state.running.lock().map_err(|e| e.to_string())?;
        if *running {
            return Err("Setup is already running".into());
        }
        *running = true;
    }

    let agent = find_agent(&agent_id)?;
    let args: Vec<String> = if agent.headless.is_empty() {
        vec![SETUP_PROMPT.to_string()]
    } else {
        agent
            .headless
            .iter()
            .map(|a| {
                if a == "{PROMPT}" {
                    SETUP_PROMPT.to_string()
                } else {
                    a.clone()
                }
            })
            .collect()
    };

    let mut child = Command::new(&agent.binary)
        .args(&args)
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .map_err(|e| format!("Could not start {}: {e}", agent.binary))?;

    let stdout = child.stdout.take().ok_or("No setup agent output")?;
    std::thread::spawn(move || {
        use std::io::{BufRead, BufReader};
        for line in BufReader::new(stdout).lines().map_while(Result::ok) {
            let _ = app.emit("setup://line", line);
        }
        let _ = app.emit("setup://done", ());
    });
    std::thread::spawn(move || {
        let _ = child.wait();
    });
    Ok(())
}

#[tauri::command]
fn reset_setup_state(state: State<'_, SetupState>) -> Result<(), String> {
    let mut running = state.running.lock().map_err(|e| e.to_string())?;
    *running = false;
    Ok(())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .manage(SetupState::default())
        .invoke_handler(tauri::generate_handler![
            platform,
            bridge_url,
            list_agents,
            default_agent,
            open_login_terminal,
            start_setup,
            reset_setup_state
        ])
        .run(tauri::generate_context!())
        .expect("error while running JARVIS desktop");
}
