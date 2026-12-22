// Copyright: Anki Software, LLC and contributors
// License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

use once_cell::sync::Lazy;
use regex::bytes::Regex;

/// CSP applied to untrusted user collection media files (mirrors qt/aqt/mediasrv.py).
pub const UNTRUSTED_MEDIA_CSP: &str = "default-src 'none'; script-src 'none'; connect-src 'none'; object-src 'none'; frame-src 'none'; child-src 'none'; base-uri 'none'; form-action 'none'; style-src 'self' 'unsafe-inline'; img-src 'self'; font-src 'self'; media-src 'self'; sandbox allow-same-origin";

/// CSP for trusted top-level Anki pages.
pub const TRUSTED_PAGE_CSP: &str = "frame-ancestors 'none'";

/// SvelteKit routes that must be treated as untrusted (display arbitrary user HTML/content).
pub const UNTRUSTED_SVELTEKIT_ROUTES: &[&str] = &["editor", "image-occlusion"];

/// All SvelteKit SPA routes served from `out/sveltekit/`.
pub const SVELTEKIT_ROUTES: &[&str] = &[
    "about",
    "addon-config",
    "addons",
    "browser",
    "card-info",
    "card-templates",
    "change-deck",
    "change-notetype",
    "congrats",
    "custom-study",
    "debug-console",
    "deck-browser",
    "deck-options",
    "editor",
    "empty-cards",
    "exporting",
    "fields",
    "filtered-deck",
    "find-dupes",
    "find-replace",
    "forget",
    "get-addons",
    "graphs",
    "html-editor",
    "image-occlusion",
    "import-anki-package",
    "import-csv",
    "import-page",
    "notetypes",
    "overview",
    "preferences",
    "profiles",
    "progress",
    "reposition",
    "reviewer",
    "set-language",
    "study-deck",
    "sync-log",
    "tag-limit",
];

static SVELTEKIT_CSP_META_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(
        r#"<meta http-equiv="content-security-policy" content="script-src 'self' ('sha256-[A-Za-z0-9+/=]+')">"#,
    )
    .expect("valid SvelteKit CSP regex")
});

pub fn is_untrusted_sveltekit_route(route: &str) -> bool {
    UNTRUSTED_SVELTEKIT_ROUTES.contains(&route)
}

pub fn untrusted_page_csp(port: u16, script_src: &str) -> String {
    format!(
        "script-src {script_src}; base-uri http://127.0.0.1:{port}; form-action 'none'; {TRUSTED_PAGE_CSP}"
    )
}

pub fn legacy_editor_csp(port: u16) -> String {
    let script_src = format!("http://127.0.0.1:{port}/_anki/ http://127.0.0.1:{port}/_addons/");
    untrusted_page_csp(port, &script_src)
}

pub fn untrusted_sveltekit_csp(port: u16, script_hash: Option<&str>) -> String {
    let mut parts = vec![
        format!("http://127.0.0.1:{port}/_anki/"),
        format!("http://127.0.0.1:{port}/_app/"),
        format!("http://127.0.0.1:{port}/_addons/"),
    ];
    if let Some(hash) = script_hash {
        parts.push(hash.to_string());
    }
    untrusted_page_csp(port, &parts.join(" "))
}

pub fn extract_sveltekit_script_hash(html: &[u8]) -> Option<String> {
    let caps = SVELTEKIT_CSP_META_RE.captures(html)?;
    let bytes = caps.get(1)?.as_bytes();
    std::str::from_utf8(bytes).ok().map(ToOwned::to_owned)
}

pub fn strip_csp_meta(html: &[u8]) -> Vec<u8> {
    SVELTEKIT_CSP_META_RE.replace_all(html, &b""[..]).into_owned()
}
