#!/usr/bin/env bash
# 用发布归档内的 Go 核心、生成器和示例验证 Debian 12 的运行库兼容性。
set -euo pipefail
if [[ $# -ne 1 || ! -f "$1" ]]; then
  echo "请指定一个 Keil2CMake 的 Linux tar.gz 安装包" >&2
  exit 2
fi

archive=$(realpath "$1")
docker run --rm -i --network none --read-only --tmpfs /tmp:exec,mode=1777 \
  --user "$(id -u):$(id -g)" --workdir /tmp \
  --mount "type=bind,source=$archive,target=/package.tar.gz,readonly" \
  debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c \
  sh -eu <<'CHECK'
getconf GNU_LIBC_VERSION
tar -xzf /package.tar.gz --strip-components=1 --wildcards '*/resources/bin/*' '*/resources/sample/*'
export KEILFORGE_ENGINE=/tmp/resources/bin/keilforge-engine/keilforge-engine
printf '%s\n' '{"project":"/tmp/resources/sample/Pulse.uvprojx","output":"/tmp/generated","compiler":"gcc"}' |
  /tmp/resources/bin/keilforge convert
test -s generated/CMakeLists.txt
grep -q '"STM32F103C8"' generated/conversion-report.json
CHECK
