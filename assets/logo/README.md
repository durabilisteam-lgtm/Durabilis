# Durabilis Brand Assets

## The mark

The Durabilis logo is a **shield containing a Merkle tree**: four leaf nodes
(one-time WOTS+C keys) hash up through two intermediate nodes into a single
glowing root — the literal structure of BIP 363 / SHRINCS, where many one-time
keys commit into one 48-byte public key root. The shield says what the name
says: durability, protection, quantum resistance.

- **Colors:** brand purple `#7c5cff` → brand teal `#4dd6a9` (gradient,
  matching the website), ink `#e8eaf6`, dark surface `#0b0d1a`
- **Geometry:** 512×512 viewBox; tree nodes at exact coordinates
  (leaves y=402, mid y=318, root y=150)

## Files

| File | Use |
|---|---|
| `mark.svg` | Primary logo mark (dark backgrounds: website, docs, decks) |
| `mark-light.svg` | Mark tuned for light backgrounds (paper, white slides) |
| `mark-mono.svg` | Single-color version using `currentColor` (stamps, watermarks, print) |
| `wordmark.svg` | Horizontal lockup: mark + DURABILIS + tagline |
| `favicon.svg` | Simplified 64×64 icon for browser tabs |
| `og-card.svg` | 1200×630 Open Graph / social share card |
| `png/` | Pre-rendered raster versions of all the above (512/1024/640×140/1200×630/64) |
| `ai-concepts/` | Three AI-generated concept alternates from the design exploration |

## Rules of use

- Minimum clear space: half the mark's height on all sides.
- Minimum size: 24px digital; the tree structure stays legible down to 24px,
  below that use `favicon.svg` (simplified).
- Don't recolor the gradient mark; use `mark-mono.svg` when only one color
  is available.
- On dark surfaces use `mark.svg`; on light surfaces `mark-light.svg`.

## Regenerating

All vector files are script-generated for consistency (edit once, regenerate
all): `scripts/make_logo.py` (SVGs) and `scripts/render_logo_pngs.py` (PNGs)
in the project repository.
