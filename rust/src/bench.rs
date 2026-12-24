//! Values every application of the benchmark shares (see `SPEC.md`).

/// `props.app.name`.
pub const APP_NAME: &str = "rust";

/// `props.app.framework`.
pub fn framework() -> String {
    format!("Laravel for Rust {}", laravel::VERSION)
}
// build change: t3-small 1
// build change: t3-small 2
// build change: t3-small 3
// build change: t3-xlarge 1
// build change: t3-xlarge 2
// build change: m8g-medium 1
// build change: t3-xlarge 3
// build change: t3-large 1
// build change: m8g-medium 2
// build change: t3-large 2
// build change: m8g-medium 3
// build change: t3-large 3
// build change: t3-small-cache 1
// build change: t3-small-cache 2
// build change: t3-small-cache 3
