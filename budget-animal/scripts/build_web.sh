#!/usr/bin/env bash
# Build the static web / PWA files into budget-animal/build/web
set -euo pipefail
cd "$(dirname "$0")/.."
flet build web --yes --route-url-strategy hash
echo "Built files are in $(pwd)/build/web"
echo "Preview with: flet serve"
