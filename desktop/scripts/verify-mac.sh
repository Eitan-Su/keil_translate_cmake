#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

product=$(node -p "require('./package.json').productName")
prefix=$(node -p "const p = require('./package.json'); p.name + '-' + p.version + '-mac-' + process.arch")
apps=(release/mac*/"$product.app")
[[ ${#apps[@]} == 1 && -d "${apps[0]}" ]]
image="release/$prefix.dmg"
archive="release/$prefix.zip"
[[ -s "$archive" && -s "$image" ]]
codesign --verify --strict --deep "${apps[0]}"
[[ "$(/usr/libexec/PlistBuddy -c 'Print CFBundleName' "${apps[0]}/Contents/Info.plist")" == "$product" ]]
[[ "${1:-}" == --release ]] || exit 0

verify_application() {
  local app=$1
  codesign --verify --strict --deep "$app"
  codesign -dv --verbose=4 "$app" 2>&1 | grep -F 'Authority=Developer ID Application:'
  codesign -dv --verbose=4 "$app" 2>&1 | grep -F '(runtime)'
  xcrun stapler validate "$app"
  spctl --assess --type execute --verbose "$app"
}

verify_application "${apps[0]}"
ditto -x -k "$archive" "$RUNNER_TEMP/mac-archive"
verify_application "$RUNNER_TEMP/mac-archive/$product.app"
codesign --verify --strict "$image"
xcrun stapler validate "$image"
spctl --assess --type open --context context:primary-signature --verbose "$image"
