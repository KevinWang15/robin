//! Embeds the Robin icon (packaging/icons/robin.ico) in the Windows
//! executable, so Explorer, Start and the taskbar show it.

fn main() {
    println!("cargo:rerun-if-changed=../../packaging/icons/robin.ico");
    // The target, not the host: this runs on Linux for cross builds too.
    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() != Ok("windows") {
        return;
    }
    let ico =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../packaging/icons/robin.ico");
    let ico = ico.canonicalize().expect("packaging/icons/robin.ico");
    let rc = std::path::Path::new(&std::env::var("OUT_DIR").unwrap()).join("robin.rc");
    // Forward slashes: the resource compiler reads backslashes as escapes.
    std::fs::write(
        &rc,
        format!(
            "1 ICON \"{}\"\n",
            ico.display().to_string().replace('\\', "/")
        ),
    )
    .unwrap();
    embed_resource::compile(&rc, embed_resource::NONE)
        .manifest_optional()
        .unwrap();
}
