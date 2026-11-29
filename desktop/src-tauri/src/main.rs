#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    #[cfg(target_os = "linux")]
    configure_linux_graphics();

    jarvis_desktop_lib::run()
}

/// Guard against Linux graphics environments that break WebKitGTK at startup.
///
/// Snap terminals (for example `snap install alacritty`) export
/// `LIBGL_DRIVERS_PATH=/snap/<app>/<rev>/usr/lib/x86_64-linux-gnu/dri`. Mesa
/// then loads those snap DRI drivers with the system EGL loader, whose DRI_Mesa
/// ABI differs, and WebKit aborts with:
///
///     libEGL fatal: did not find extension DRI_Mesa version 1
///
/// The DRI driver path is read at runtime, so clearing it here is enough even
/// when the process was launched from a snap terminal. Set `JARVIS_KEEP_ENV=1`
/// to opt out of all of this.
#[cfg(target_os = "linux")]
fn configure_linux_graphics() {
    if std::env::var_os("JARVIS_KEEP_ENV").is_some() {
        return;
    }

    for key in ["LIBGL_DRIVERS_PATH", "LIBVA_DRIVERS_PATH"] {
        let tainted = std::env::var(key)
            .map(|value| value.contains("/snap/"))
            .unwrap_or(false);
        if tainted {
            // SAFETY: called once, before Tauri/WebKit creates any process.
            std::env::remove_var(key);
        }
    }

    // WebKitGTK probes a surfaceless EGL display for its DMABuf renderer.
    // JARVIS's UI is plain HTML/CSS, so it does not need that path.
    if std::env::var_os("WEBKIT_DISABLE_DMABUF_RENDERER").is_none() {
        // SAFETY: called once, before Tauri/WebKit creates any process.
        std::env::set_var("WEBKIT_DISABLE_DMABUF_RENDERER", "1");
    }
}
