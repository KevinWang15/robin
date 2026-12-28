//! Watching the system clipboard, writing to it, and pasting into the app
//! that was in front (docs/clipboard.md). Every change the OS reports ends as
//! one [`ClipEvent`]: a capture, a skip with its reason, or Robin's own
//! write.

use robin_core::clipboard::{Capture, Content};

pub mod convert;
#[cfg(target_os = "macos")]
pub(crate) mod macos;
#[cfg(windows)]
pub(crate) mod windows;

#[derive(Clone, Debug)]
pub struct ClipEvent {
    /// Milliseconds since the Unix epoch.
    pub at: i64,
    /// The app that put it there (executable name on Windows), when known.
    pub source_app: Option<String>,
    pub kind: ClipEventKind,
}

#[derive(Clone, Debug)]
pub enum ClipEventKind {
    Captured(Capture),
    /// Robin wrote this (pasting an entry); carries the entry id.
    OwnWrite(String),
}

pub type OnClip = Box<dyn Fn(ClipEvent) + Send + 'static>;

/// What the clipboard watcher checks while reading; replaced whole when
/// settings change.
#[derive(Clone, Debug)]
pub struct CaptureConfig {
    pub max_text_bytes: usize,
    pub max_image_bytes: usize,
    /// App names (or executables) whose copies are skipped before reading the
    /// clipboard payload.
    pub excluded_apps: Vec<String>,
    /// When true, copies with OS private/transient markers are kept instead of
    /// skipped with `Skip::Private`.
    pub ignore_private_markers: bool,
}

impl CaptureConfig {
    pub fn from_config(c: &robin_core::config::Clipboard) -> Self {
        let limits = robin_core::clipboard::Limits::default();
        CaptureConfig {
            max_text_bytes: limits.max_text_bytes,
            max_image_bytes: limits.max_image_bytes,
            excluded_apps: c.excluded_apps.iter().map(|a| a.to_lowercase()).collect(),
            ignore_private_markers: c.ignore_private_markers,
        }
    }

    pub fn is_excluded(&self, source_app: Option<&str>) -> bool {
        let Some(app) = source_app else {
            return false;
        };
        let app = app.trim().to_lowercase();
        if app.is_empty() {
            return false;
        }
        let app_stem = strip_app_suffix(&app);
        self.excluded_apps.iter().any(|x| {
            let x = x.trim().to_lowercase();
            !x.is_empty() && (app == x || app_stem == strip_app_suffix(&x))
        })
    }
}

fn strip_app_suffix(s: &str) -> &str {
    s.strip_suffix(".exe")
        .or_else(|| s.strip_suffix(".app"))
        .unwrap_or(s)
}

pub fn now_ms() -> i64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_or(0, |d| d.as_millis() as i64)
}

/// Watches the clipboard until dropped.
pub struct Watcher {
    #[cfg(windows)]
    inner: windows::Watcher,
    #[cfg(target_os = "macos")]
    inner: macos::Watcher,
}

impl Watcher {
    /// Starts watching; `on_clip` is called on a background thread. `None`
    /// where capture isn't implemented yet (Linux: later in M5).
    pub fn start(config: CaptureConfig, on_clip: OnClip) -> anyhow::Result<Option<Watcher>> {
        #[cfg(windows)]
        return Ok(Some(Watcher {
            inner: windows::Watcher::start(config, on_clip)?,
        }));
        #[cfg(target_os = "macos")]
        return Ok(Some(Watcher {
            inner: macos::Watcher::start(config, on_clip)?,
        }));
        #[cfg(not(any(windows, target_os = "macos")))]
        {
            let _ = (config, on_clip);
            Ok(None)
        }
    }

    /// Replaces the capture configuration for subsequent clipboard reads.
    pub fn update(&self, config: CaptureConfig) {
        #[cfg(any(windows, target_os = "macos"))]
        self.inner.update(config);
        #[cfg(not(any(windows, target_os = "macos")))]
        let _ = config;
    }

    /// Puts `content` on the clipboard, marked as Robin's own write for
    /// entry `id`, so the watcher doesn't record it as a new copy.
    pub fn write(&self, content: &Content, id: &str) -> anyhow::Result<()> {
        #[cfg(any(windows, target_os = "macos"))]
        return self.inner.write(content, id);
        #[cfg(not(any(windows, target_os = "macos")))]
        {
            let _ = (content, id);
            anyhow::bail!("writing the clipboard isn't implemented on this OS yet")
        }
    }
}

/// The window (or app PID on macOS) in front before Robin showed itself, to
/// paste into.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Target(pub usize);

/// Whether Robin can paste directly into the previous app (Ctrl+V / Cmd+V).
/// False on macOS until Accessibility permission is granted, and on Wayland.
pub fn can_paste() -> bool {
    #[cfg(windows)]
    return true;
    #[cfg(target_os = "macos")]
    return macos::can_paste();
    #[cfg(not(any(windows, target_os = "macos")))]
    false
}

/// The current foreground window (call before Robin takes the foreground).
pub fn foreground() -> Option<Target> {
    #[cfg(windows)]
    return windows::foreground();
    #[cfg(target_os = "macos")]
    return macos::foreground();
    #[cfg(not(any(windows, target_os = "macos")))]
    None
}

/// Gives `target` the foreground back and sends Ctrl+V (Cmd+V on macOS).
/// Blocks for up to half a second waiting for the target; call off the UI
/// thread.
pub fn paste_into(target: Target) -> anyhow::Result<()> {
    #[cfg(windows)]
    return windows::paste_into(target);
    #[cfg(target_os = "macos")]
    return macos::paste_into(target);
    #[cfg(not(any(windows, target_os = "macos")))]
    {
        let _ = target;
        anyhow::bail!("pasting isn't implemented on this OS yet")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn excluded_app_matching_handles_case_and_platform_suffixes() {
        let cfg = CaptureConfig {
            max_text_bytes: 4 << 20,
            max_image_bytes: 64 << 20,
            excluded_apps: vec![
                "KeePassXC.exe".into(),
                "1Password".into(),
                "Bitwarden.app".into(),
                "   ".into(),
            ],
            ignore_private_markers: false,
        };
        assert!(cfg.is_excluded(Some("keepassxc.exe")));
        assert!(cfg.is_excluded(Some("KeePassXC")));
        assert!(cfg.is_excluded(Some("1Password")));
        assert!(cfg.is_excluded(Some("1password.app")));
        assert!(cfg.is_excluded(Some("Bitwarden")));
        assert!(!cfg.is_excluded(Some("Notepad.exe")));
        assert!(!cfg.is_excluded(Some("")));
        assert!(!cfg.is_excluded(None));
    }
}
