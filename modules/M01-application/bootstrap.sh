#!/usr/bin/env bash
set -euo pipefail
revision="${1:-}"
if [[ ! "$revision" =~ ^[0-9a-fA-F]{40}$ ]]; then
  echo 'Supply a reviewed full upstream commit SHA' >&2
  exit 2
fi
target="${2:-.work/eshop}"
if [[ -e "$target" ]]; then
  echo 'Target already exists; refusing to overwrite' >&2
  exit 2
fi
mkdir -p "$(dirname "$target")"
git clone https://github.com/dotnet/eShop.git "$target"
git -C "$target" checkout --detach "$revision"
git -C "$target" rev-parse HEAD
