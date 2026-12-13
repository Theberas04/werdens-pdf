#!/usr/bin/env bash
# Stage the Werdens PDF Nightly-only handoff for the Arch packager.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
source_tree="$1"
work="$2"
destination="$3"
basename="$4"
stage="$work/$basename"

mkdir -p "$work"
cp -R "$source_tree" "$stage"
mkdir "$stage/bin/.werdenspdf-nightly"
mv "$stage/bin/werdenspdf" "$stage/bin/.werdenspdf-nightly/werdenspdf"
cp "$here/nightly-arch-launch.sh" "$stage/bin/werdenspdf"
chmod 755 "$stage/bin/werdenspdf"
# Keep OCR models under share/werdenspdf-nightly so the Arch nightly package can install
# side-by-side with stable nl.werdensmedia.werdenspdf without file conflicts on /usr/share/werdenspdf.
if [[ -d "$stage/share/werdenspdf" ]]; then
  mv "$stage/share/werdenspdf" "$stage/share/werdenspdf-nightly"
fi
tar -C "$work" -czf "$destination/$basename.tar.gz" "$basename"
echo "wrote $destination/$basename.tar.gz"
