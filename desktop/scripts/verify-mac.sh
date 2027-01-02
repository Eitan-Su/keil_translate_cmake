#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

mode=${1:-}
[[ "$mode" == adhoc || "$mode" == notarized ]] || { echo "Invalid macOS signing mode" >&2; exit 1; }
product=$(node -p "require('./package.json').productName")
prefix=$(node -p "const p = require('./package.json'); p.name + '-' + p.version + '-mac-' + process.arch")
apps=(release/mac*/"$product.app")
[[ ${#apps[@]} == 1 && -d "${apps[0]}" ]]
image="release/$prefix.dmg"
archive="release/$prefix.zip"
[[ -s "$archive" && -s "$image" ]]
verify_application() {
  local app=$1
  [[ "$(/usr/libexec/PlistBuddy -c 'Print CFBundleName' "$app/Contents/Info.plist")" == "$product" ]]
  codesign --verify --strict --deep "$app"
  if [[ "$mode" == adhoc ]]; then
    codesign -dv --verbose=4 "$app" 2>&1 | grep -F 'Signature=adhoc'
    return
  fi
  codesign -dv --verbose=4 "$app" 2>&1 | grep -F 'Authority=Developer ID Application:'
  codesign -dv --verbose=4 "$app" 2>&1 | grep -F '(runtime)'
  xcrun stapler validate "$app"
  spctl --assess --type execute --verbose "$app"
}

verify_application "${apps[0]}"
ditto -x -k "$archive" "$RUNNER_TEMP/mac-archive"
verify_application "$RUNNER_TEMP/mac-archive/$product.app"
if [[ "$mode" == notarized ]]; then
  codesign --verify --strict "$image"
  xcrun stapler validate "$image"
  spctl --assess --type open --context context:primary-signature --verbose "$image"
fi
printf '%s\n' "$mode" > release/SIGNING.txt
