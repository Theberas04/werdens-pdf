#!/usr/bin/env python3
"""Rebrand PdfCraft into Werdens PDF (Werdens Media).

Run from the repository root:  python3 tools/rebrand.py

The machine id is hyphen-free (`werdenspdf`), not `werdens-pdf`: the hyphen
breaks Rust crate paths and the i18n word-id syntax (`module.camelCase`). The
GitHub repo keeps the hyphen.

What it does, in order:
 1. protects the third-party names that must stay: the git dependencies under
    storytold/ (craft-libs, craft-ai-integrations, the egui / winit / cpal
    forks, the sibling Craft app repos), the vendored crates' author string
    `PdfCraft contributors`, and any `storytold/<repo>` that is not ours;
 2. points every upstream-owned URL at the fork's own repository;
 3. renames the brand: PdfCraft -> Werdens PDF, pdfcraft -> werdenspdf,
    ArtCraft -> Werdens Media, ai.storyteller.<id> -> nl.werdensmedia.<id>,
    storytold -> Theberas04;
 4. restores the protected names;
 5. renames every file and directory whose name carries the brand;
 6. deletes the upstream ArtCraft artwork;
 7. applies the post-patches: code that borrowed the upstream app identity out
    of craft-libs (`craft::update::suite::PDFCRAFT`) gets Werdens Media's own.

`vendor/` is skipped entirely: it is a byte-for-byte snapshot of third-party
crates with a SHA-256 table in `vendor/README.md`, so renaming anything inside
would break its provenance. Its own prose stays upstream's.

Idempotent: a second run reports 0 rewritten files and fails loud if any
upstream word survives outside a protected dependency.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()

OUR_REPO = "https://github.com/Theberas04/werdens-pdf"
KANTOOR_REPO = "https://github.com/Theberas04/werdens-kantoor"

TEXT_SUFFIXES = {
    ".rs", ".toml", ".json", ".yml", ".yaml", ".md", ".html", ".css", ".rc",
    ".xml", ".ps1", ".sh", ".py", ".plist", ".entitlements", ".txt", ".in",
    ".gitattributes", ".gitignore", ".svg", ".mjs", ".js", ".ts", ".cfg",
    ".wxs", ".wxi", ".desktop", ".rev", ".nix",
}

# `vendor/` is a snapshot of third-party crates with its own SHA-256 table.
SKIP_DIRS = {".git", "target", "node_modules", "vendor"}

# These files name upstream on purpose and must NOT go through the replacement:
# the provenance and licence note has to keep the original author and repo.
# Hand-maintained.
SKIP_FILES = {
    SELF,
    ROOT / "ATTRIBUTION.md",
    ROOT / "NOTICE",
    ROOT / "LICENSE-MIT",
    ROOT / "LICENSE-APACHE",
    ROOT / "README.md",
}

# Third-party names that belong to somebody else and must survive untouched.
# Matches only the `storytold/` prefix when the repo behind it is NOT ours.
PROTECT_RE = re.compile(r"storytold/(?!pdfcraft\b|craft-launcher\b)")
PROTECT_TOKEN = "\x01ST\x01"

# Names/strings that carry the brand but belong to upstream: the attribution of
# the assets we did NOT draw must keep naming PdfCraft's contributors.
PROTECT_EXACT = [
    ("PdfCraft contributors", "\x01PCC\x01"),
]

# Upstream's own addresses -> ours. Longest first.
URLS = [
    ("https://github.com/storytold/pdfcraft", OUR_REPO),
    ("https://github.com/storytold/craft-launcher", KANTOOR_REPO),
    ("https://getartcraft.com/apps/pdfcraft", OUR_REPO),
    ("https://getartcraft.com", OUR_REPO),
    ("https://discord.gg/artcraft", OUR_REPO),
    ("https://x.com/get_artcraft", OUR_REPO),
    ("https://www.instagram.com/officialartcraftstudios", OUR_REPO),
    ("https://www.linkedin.com/company/artcraft-ai", OUR_REPO),
    ("https://www.youtube.com/@OfficialArtcraftStudios", OUR_REPO),
    ("https://www.tiktok.com/@artcraft.studios", OUR_REPO),
]

# A camelCase identifier continuation (`PdfCraftApp`, `PdfCraftData`): the
# display name must never land inside a Rust type or a data-directory name.
CAMEL_RE = re.compile(r"PdfCraft(?=[A-Za-z0-9_])")

RENAME = [
    ("PDFCRAFT", "WERDENSPDF"),
    ("PDFCraft", "Werdens PDF"),
    ("PdfCraft", "Werdens PDF"),
    # Identifier-shaped uses (`PdfcraftExe`, a WiX id) carry no spaces.
    ("Pdfcraft", "Werdenspdf"),
    ("pdfcraft", "werdenspdf"),
    # The upstream brand owner's name (the `LicenseRef-Storyteller-Trademark`
    # licence id and its prose): no space, so the SPDX ref stays valid.
    ("Storyteller", "Werdensmedia"),
    ("ARTCRAFT", "WERDENS_MEDIA"),
    ("ArtCraft", "Werdens Media"),
    ("artcraft", "werdensmedia"),
    # Escaped form (`ai\.storyteller\.`) first, then the plain one.
    (r"ai\.storyteller\.", r"nl\.werdensmedia\."),
    ("ai.storyteller.", "nl.werdensmedia."),
    ("storyteller.ai", "werdens.nl"),
    ("storyteller", "werdensmedia"),
    # Upstream's company name and its signing identity (a different brand from
    # ArtCraft, so the rules above missed it). The full X.509 subject first.
    ("CN=Learning Machines Inc, O=Learning Machines Inc, L=Atlanta, S=Georgia, C=US",
     "CN=Werdens Media, O=Werdens Media, C=NL"),
    ("L=Atlanta, S=Georgia, C=US", "C=NL"),
    ("Learning Machines LLC", "Werdens Media"),
    ("Learning Machines Inc", "Werdens Media"),
    ("Learning Machines", "Werdens Media"),
    ("LearningMachinesInc", "WerdensMedia"),
    ("learningmachines", "werdensmedia"),
    ("storytold", "Theberas04"),
]

# Upstream's own artwork and screenshots: gone from the fork. The three SVGs the
# app embeds by path are regenerated by `tools/make_brand.py` (which is why the
# guard below never deletes a file that already carries our gradient).
DELETE = [
    "docs/brand/werdensmedia-mark.svg",
    "docs/brand/werdensmedia-logo.svg",
    "docs/brand/werdensmedia-logo-white.svg",
    "docs/brand/werdensmedia-mark-black.svg",
    "docs/brand/werdensmedia-mark.png",
    "docs/brand/werdensmedia-mark-black.png",
    "docs/brand/werdensmedia-logo.png",
    "docs/brand/werdensmedia-logo-white.png",
    "docs/brand/LICENSE-brand.txt",
    "docs/images",
    ".github/FUNDING.yml",
]

# Werdens Media's own artwork carries this gradient; anything with it is ours
# and must survive a re-run (idempotency).
OUR_MARKER = b"#41DBE9"


def _is_ours(p: Path) -> bool:
    try:
        return OUR_MARKER in p.read_bytes()
    except OSError:
        return False

# Code that reaches into craft-libs for the upstream app identity cannot be
# renamed: Werdens Media declares its own. Applied after the rename, so the
# "old" text is the already-renamed form.
POST_PATCHES = [
    (
        """/// Werdens PDF as craft-update knows it, with its 128 px icon and accent colour: the update
/// prompt shows both, and an AppImage's menu entry gets the icon.
#[cfg(not(target_arch = "wasm32"))]
pub const UPDATE_APP: craft::update::app::App = craft::update::app::App {
    icon_png: Some(include_bytes!("../../../assets/app-icon/hicolor/128x128/apps/nl.werdensmedia.werdenspdf.png")),
    accent: Some([0xb7, 0x02, 0x28]),
    ..craft::update::suite::WERDENSPDF
};""",
        """/// Werdens PDF as the updater knows it, with its 128 px icon and accent colour: the update
/// prompt shows both, and an AppImage's menu entry gets the icon. Werdens Media declares its
/// own app here instead of borrowing a suite constant from the external craft-libs, which
/// only knows the upstream apps.
#[cfg(not(target_arch = "wasm32"))]
pub const UPDATE_APP: craft::update::app::App = craft::update::app::App {
    id: "werdenspdf",
    name: "Werdens PDF",
    tagline: "PDF lezen en bewerken",
    repo: "Theberas04/werdens-pdf",
    former_ids: &[],
    former_names: &[],
    icon_png: Some(include_bytes!("../../../assets/app-icon/hicolor/128x128/apps/nl.werdensmedia.werdenspdf.png")),
    accent: Some([0x41, 0xdb, 0xe9]),
    developer: "Werdens Media",
    bundle_id_override: Some("nl.werdensmedia.werdenspdf"),
};""",
    ),
]


def text_files() -> list[Path]:
    out = []
    for p in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if not p.is_file() or p in SKIP_FILES:
            continue
        if p.suffix.lower() in TEXT_SUFFIXES or p.name in {".gitattributes", ".gitignore"}:
            out.append(p)
    return out


def rewrite(text: str) -> str:
    text = PROTECT_RE.sub(PROTECT_TOKEN, text)
    for old, token in PROTECT_EXACT:
        text = text.replace(old, token)
    for old, new in URLS:
        text = text.replace(old, new)
    text = CAMEL_RE.sub("Werdenspdf", text)
    for old, new in RENAME:
        text = text.replace(old, new)
    for old, token in PROTECT_EXACT:
        text = text.replace(token, old)
    text = text.replace(PROTECT_TOKEN, "storytold/")
    for old, new in POST_PATCHES:
        text = text.replace(old, new)
    return text


def rename_paths() -> int:
    renamed = 0
    paths = sorted((p for p in ROOT.rglob("*") if not any(x in SKIP_DIRS for x in p.parts)),
                   key=lambda p: len(p.parts), reverse=True)
    for p in paths:
        new = rewrite(p.name)
        if new == p.name:
            continue
        target = p.with_name(new)
        if target.exists():
            continue
        p.rename(target)
        renamed += 1
    return renamed


def main() -> None:
    changed = 0
    for path in text_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raw = path.read_bytes()
            new = rewrite(raw.decode("latin-1")).encode("latin-1")
            if new != raw:
                path.write_bytes(new)
                changed += 1
            continue
        except OSError:
            continue
        new = rewrite(text)
        if new != text:
            path.write_text(new, encoding="utf-8")
            changed += 1

    renamed = rename_paths()

    removed = 0
    for rel in DELETE:
        p = ROOT / rel
        if not p.exists() or (p.is_file() and _is_ours(p)):
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()
        removed += 1

    print(f"{changed} bestanden herschreven, {renamed} paden hernoemd, {removed} paden verwijderd")
    check()


UPSTREAM_WORDS = ("pdfcraft", "artcraft", "storyteller")
SOURCE_SUFFIXES = (".rs", ".toml", ".json", ".rc", ".md", ".yml", ".wxs", ".desktop", ".xml", ".py", ".sh")


def check() -> None:
    """Meldt wat de rebrand heeft laten liggen. Faalt met een melding, niet stil."""
    leftovers: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        posix = path.as_posix()
        if "/.git/" in posix or "/target/" in posix or "/vendor/" in posix or path in SKIP_FILES:
            continue
        if path.name == "rebrand.py":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        # Protected dependency names (`storytold/craft-libs`, `PdfCraft contributors`, …) are allowed.
        cleaned = PROTECT_RE.sub("storytold/", text)
        for old, _ in PROTECT_EXACT:
            cleaned = cleaned.replace(old, "craft-x")
        low = cleaned.lower()
        for word in UPSTREAM_WORDS:
            if word in low:
                leftovers.append(f"{path.relative_to(ROOT)}: {word}")

    print(f"controle — nog upstream-woorden: {len(leftovers)}")
    for hit in leftovers[:25]:
        print(f"  {hit}")
    if leftovers:
        raise SystemExit("rebrand: upstream-woorden blijven staan; los ze op en draai opnieuw")


if __name__ == "__main__":
    main()
