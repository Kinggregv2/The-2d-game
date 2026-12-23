#!/bin/sh
# Builds the Fedora, Debian and Arch packages into dist/.
# Usage: sh build_packages.sh [version]
# Needs uv and nfpm (go install github.com/goreleaser/nfpm/v2/cmd/nfpm@latest).
set -e
here=$(cd "$(dirname "$0")" && pwd)
export VERSION="${1:-0.1.0}"
sh "$here/build_linux.sh"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
tar -xzf "$here/dist/1d-game-linux.tar.gz" -C "$work"
cp "$here/1d-game.desktop" "$here/LICENSE" "$here/nfpm.yaml" "$work/"
cd "$work"
for format in rpm deb archlinux; do
  nfpm package --config nfpm.yaml --packager "$format" --target "$here/dist/"
done
