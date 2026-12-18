#!/usr/bin/env bash
set -euo pipefail
module_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
target="${1:-.work/eshop}"
expected="$(tr -d '\r\n' < "$module_dir/upstream.sha")"
[[ "$(git -C "$target" rev-parse HEAD)" == "$expected" ]] || { echo "Unexpected upstream SHA" >&2; exit 2; }
[[ -z "$(git -C "$target" status --porcelain)" ]] || { echo "Checkout is not clean" >&2; exit 2; }
git -C "$target" apply --check "$module_dir/azure-lab/apphost.patch"
git -C "$target" apply "$module_dir/azure-lab/apphost.patch"
[[ "$(git -C "$target" diff --name-only)" == "src/eShop.AppHost/AppHost.cs" ]] || { echo "Unexpected patched file" >&2; exit 1; }
