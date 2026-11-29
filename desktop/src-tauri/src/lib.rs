//! Tauri 2 core for JARVIS.
//!
//! The frontend never gets raw shell access: it calls these narrow commands.
//! The agent engine and the voice sidecar are separate processes; computer use
//! is delegated to an MCP server, not implemented in this crate.

use std::{collections::HashMap, process::Command, sync::Mutex};

use tauri::{Emitter, State};

/// Shared setup instructions, kept in one place so Python and Rust agree.
const SETUP_PROMPT: &str = include_str!("../../../config/setup-prompt.md");

#[derive(Default)]
struct SetupState {
    running: Mutex<bool>,
}

#[tauri::command]
fn platform() -> String {
    std::env::consts::OS.to_string()
}

#[tauri::command]
fn detect_clis() -> HashMap<String, bool> {
    let finder = if cfg!(windows) { "where" } else { "which" };
    let mut result = HashMap::new();
    for name in ["claude", "opencode", "python3", "node", "npm", "open-computer-use"] {
        let found = Command::new(finder)
            .arg(name)
            .output()
            .map(|o| o.status.success())
            .unwrap_or(false);
        result.insert(name.to_string(), found);
    }
    result
}

#[tauri::command]
fn bridge_url() -> String {
    "http://127.0.0.1:8787".to_string()
}

/// Interactive authentication cannot be completed inside a WebView. Open a
/// real terminal so the user can log in with their existing CLI account.
#[tauri::command]
fn open_login_terminal() -> Result<(), String> {
    if cfg!(target_os = "windows") {
        Command::new("cmd")
            .args(["/C", "start", "", "claude", "login"])
            .spawn()
            .map_err(|e| e.to_string())?;
    } else if cfg!(target_os = "macos") {
        Command::new("osascript")
            .args([
                "-e",
                "tell application \"Terminal\" to do script \"claude login\"",
            ])
            .spawn()
            .map_err(|e| e.to_string())?;
    } else {
        let candidates = [
            ("x-terminal-emulator", vec!["-e", "claude login"]),
            ("gnome-terminal", vec!["--", "claude", "login"]),
            ("konsole", vec!["-e", "claude login"]),
            ("xfce4-terminal", vec!["-e", "claude login"]),
        ];
        let mut started = false;
        for (bin, args) in candidates {
            if Command::new(bin).args(args).spawn().is_ok() {
                started = true;
                break;
            }
        }
        if !started {
            return Err("No terminal emulator found; run `claude login` in a terminal".into());
        }
    }
    Ok(())
}

/// Run the first-run setup agent in plan mode. Every stdout line is streamed
/// to the UI as a Tauri event. The agent proposes changes; the Rust side never
/// applies them without an explicit user action.
#[tauri::command]
async fn start_setup(app: tauri::AppHandle, state: State<'_, SetupState>) -> Result<(), String> {
    {
        let mut running = state.running.lock().map_err(|e| e.to_string())?;
        if *running {
            return Err("Setup is already running".into());
        }
        *running = true;
    }

    let mut child = Command::new("claude")
        .args([
            "-p",
            SETUP_PROMPT,
            "--output-format",
            "stream-json",
            "--permission-mode",
            "plan",
        ])
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .map_err(|e| format!("Could not start Claude Code CLI: {e}"))?;

    let stdout = child.stdout.take().ok_or("No setup agent output")?;
    std::thread::spawn(move || {
        use std::io::{BufRead, BufReader};
        for line in BufReader::new(stdout).lines().map_while(Result::ok) {
            let _ = app.emit("setup://line", line);
        }
        let _ = app.emit("setup://done", ());
    });

    // Clear the flag when the process exits.
    std::thread::spawn(move || {
        let _ = child.wait();
    });
    // The UI re-enables the button on setup://done, so release the flag there
    // on the next call via a small delay-free reset command.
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
        .plugin(tauri_plugin_global_shortcut::init())
        .manage(SetupState::default())
        .invoke_handler(tauri::generate_handler![
            platform,
            detect_clis,
            bridge_url,
            open_login_terminal,
            start_setup,
            reset_setup_state
        ])
        .run(tauri::generate_context!())
        .expect("error while running JARVIS desktop");
}
