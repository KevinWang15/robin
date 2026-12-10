//! The Robin mark, rendered from vector SVG: a perched robin silhouette with a
//! crimson breast (docs/design.md). [`logo_rgba`] is the bare mark (the macOS
//! menu bar template icon); [`app_icon_rgba`] puts it on a dark rounded tile,
//! the app icon for windows, the taskbar, and executables, readable on light
//! and dark backgrounds.

const MARK_SVG: &str = r##"<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <path fill="#F3F5F8" fill-rule="evenodd" d="M 41.4 10.4 C 46.8 10.4, 50.5 13.6, 51.0 17.8 L 57.8 19.5 L 49.2 21.8 C 46.8 21.5, 44.4 21.6, 42.0 22.0 C 37.4 22.8, 33.8 25.8, 30.8 30.4 C 27.2 35.8, 24.2 41.2, 21.4 46.2 L 11.6 53.4 C 10.1 54.5, 8.0 53.2, 8.8 51.4 L 16.0 38.0 C 17.8 31.0, 21.0 25.0, 26.4 20.6 C 29.2 18.2, 31.8 17.2, 33.8 14.6 C 35.8 12.0, 38.4 10.4, 41.4 10.4 Z M 45.0 14.5 A 1.85 1.85 0 1 0 45.0 18.2 A 1.85 1.85 0 1 0 45.0 14.5 Z" />
  <path fill="#E8344E" d="M 47.0 23.8 C 47.6 27.4, 48.6 33.2, 46.6 38.8 C 44.0 45.4, 38.4 49.4, 31.2 49.4 C 28.0 49.4, 25.2 48.6, 23.4 47.0 C 25.6 41.6, 28.8 35.8, 32.4 31.0 C 35.6 26.8, 39.2 24.2, 43.0 24.0 C 44.4 23.9, 45.8 23.8, 47.0 23.8 Z" />
</svg>"##;

const APP_ICON_SVG: &str = r##"<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="tile" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1B2130" />
      <stop offset="100%" stop-color="#0D1017" />
    </linearGradient>
  </defs>
  <rect x="1.6" y="1.6" width="60.8" height="60.8" rx="14.0" fill="url(#tile)" stroke="#43495C" stroke-width="1.3" />
  <g transform="translate(7.68, 7.68) scale(0.76)">
    <path fill="#F3F5F8" fill-rule="evenodd" d="M 41.4 10.4 C 46.8 10.4, 50.5 13.6, 51.0 17.8 L 57.8 19.5 L 49.2 21.8 C 46.8 21.5, 44.4 21.6, 42.0 22.0 C 37.4 22.8, 33.8 25.8, 30.8 30.4 C 27.2 35.8, 24.2 41.2, 21.4 46.2 L 11.6 53.4 C 10.1 54.5, 8.0 53.2, 8.8 51.4 L 16.0 38.0 C 17.8 31.0, 21.0 25.0, 26.4 20.6 C 29.2 18.2, 31.8 17.2, 33.8 14.6 C 35.8 12.0, 38.4 10.4, 41.4 10.4 Z M 45.0 14.5 A 1.85 1.85 0 1 0 45.0 18.2 A 1.85 1.85 0 1 0 45.0 14.5 Z" />
    <path fill="#E8344E" d="M 47.0 23.8 C 47.6 27.4, 48.6 33.2, 46.6 38.8 C 44.0 45.4, 38.4 49.4, 31.2 49.4 C 28.0 49.4, 25.2 48.6, 23.4 47.0 C 25.6 41.6, 28.8 35.8, 32.4 31.0 C 35.6 26.8, 39.2 24.2, 43.0 24.0 C 44.4 23.9, 45.8 23.8, 47.0 23.8 Z" />
  </g>
</svg>"##;

/// The bare mark, straight RGBA, `size` × `size`, transparent around it.
pub fn logo_rgba(size: u32) -> Vec<u8> {
    render_svg(MARK_SVG, size)
}

/// The app icon: the mark on a dark rounded tile.
pub fn app_icon_rgba(size: u32) -> Vec<u8> {
    render_svg(APP_ICON_SVG, size)
}

fn render_svg(svg: &str, size: u32) -> Vec<u8> {
    if size == 0 {
        return Vec::new();
    }
    let tree = resvg::usvg::Tree::from_str(svg, &resvg::usvg::Options::default())
        .expect("built-in Robin SVG must parse");
    let mut pixmap = resvg::tiny_skia::Pixmap::new(size, size).expect("icon pixmap");
    let svg_size = tree.size();
    let scale = size as f32 / svg_size.width().max(svg_size.height());
    resvg::render(
        &tree,
        resvg::tiny_skia::Transform::from_scale(scale, scale),
        &mut pixmap.as_mut(),
    );
    // tiny-skia outputs premultiplied RGBA; callers expect straight RGBA.
    let mut out = Vec::with_capacity((size * size * 4) as usize);
    for p in pixmap.pixels() {
        let c = p.demultiply();
        out.extend_from_slice(&[c.red(), c.green(), c.blue(), c.alpha()]);
    }
    out
}

#[cfg(test)]
mod tests {
    #[test]
    fn mark_and_app_icon() {
        let n = 64;
        let at = |px: &[u8], x: u32, y: u32| px[((y * n + x) * 4) as usize..][..4].to_vec();
        let logo = super::logo_rgba(n);
        // Crimson breast center at (38, 38) in the 64×64 viewBox.
        assert_eq!(&at(&logo, 38, 38)[..3], &[232, 52, 78]);
        // Negative-space eye cutout and outer edge are transparent.
        assert_eq!(at(&logo, 45, 16)[3], 0);
        assert_eq!(at(&logo, 1, 32)[3], 0);
        let icon = super::app_icon_rgba(n);
        // Inside the 76%-scaled centered bird: 7.68 + 38 * 0.76 ≈ 36.6.
        assert_eq!(&at(&icon, 37, 37)[..3], &[232, 52, 78]);
        // The tile is opaque between the mark and its edge; corners are clear.
        assert_eq!(at(&icon, 32, 6)[3], 255);
        assert_eq!(at(&icon, 0, 0)[3], 0);
    }
}
