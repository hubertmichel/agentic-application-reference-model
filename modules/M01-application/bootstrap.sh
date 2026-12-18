#!/usr/bin/env bash
set -euo pipefail

module_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
pinned="$(tr -d '\r\n' < "$module_dir/upstream.sha")"
revision="${1:-$pinned}"
target="${2:-.work/eshop}"
if [[ ! "$pinned" =~ ^[0-9a-f]{40}$ || "$revision" != "$pinned" ]]; then
  echo 'Revision is not the reviewed M01 pin; update upstream.sha through review.' >&2
  exit 2
fi
if [[ -e "$target" || -L "$target" ]]; then
  echo 'Target already exists; refusing to overwrite' >&2
  exit 2
fi
mkdir -p "$(dirname "$target")"
git init -q "$target"
git -C "$target" remote add origin https://github.com/dotnet/eShop.git
git -C "$target" fetch --no-tags --depth=1 origin "$revision"
git -C "$target" checkout --detach FETCH_HEAD
actual="$(git -C "$target" rev-parse HEAD)"
[[ "$actual" == "$pinned" ]] || { echo 'Commit verification failed' >&2; exit 1; }
printf 'M01 upstream: %s\n' "$actual"
