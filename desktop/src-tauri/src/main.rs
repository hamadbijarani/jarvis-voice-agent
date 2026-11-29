#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    #[cfg(target_os = "linux")]
    configure_linux_graphics();

    jarvis_desktop_lib::run()
}

/// WebKitGTK probes a surfaceless EGL display at startup for its DMABuf
/// renderer. On some Linux setups (packaged apps, mixed Mesa versions, remote
/// or virtual displays) the EGL loader and the system DRI driver disagree and
/// the process dies with:
///
///     libEGL fatal: did not find extension DRI_Mesa version 1
///
/// JARVIS's UI is plain HTML/CSS and needs no GPU compositing, so disable that
/// probe by default. Users can still opt back in by setting the variable
/// themselves before launching.
#[cfg(target_os = "linux")]
fn configure_linux_graphics() {
    if std::env::var_os("WEBKIT_DISABLE_DMABUF_RENDERER").is_none() {
        // SAFETY: called once, before Tauri/WebKit creates any process.
        std::env::set_var("WEBKIT_DISABLE_DMABUF_RENDERER", "1");
    }
}
