#!/usr/bin/env bash
# 논문 2.5D 모션 워커용 고정 런타임(Linux/Ubuntu) 설치 준비 코드 — **기본 비활성**이다.
# PAPER_MOTION_RUNTIME_INSTALL=1 일 때만 일한다. 어떤 워크플로도 이 파일을 부르지 않는다(운영 Actions 연결·활성화는 소유자 승인 몫).
# 고정: Node 22 이상 · hyperframes 0.9.72 · GSAP 3.15.0(dist/gsap.min.js sha256 아래) · chrome-headless-shell 158.0.8127.36.
# 설치 위치는 PAPER_MOTION_RUNTIME_DIR(기본 ./.paper-motion-runtime). 끝나면 워커가 읽을 환경변수를 출력한다.
set -euo pipefail

if [ "${PAPER_MOTION_RUNTIME_INSTALL:-}" != "1" ]; then
  echo "paper_motion 런타임 설치는 기본 비활성이다(PAPER_MOTION_RUNTIME_INSTALL=1 이 있어야 일한다)."
  exit 0
fi

HF_VERSION="0.9.72"
GSAP_VERSION="3.15.0"
GSAP_SHA256="92bb9a96476f983d212a2bc4f54c889039c1696dd4461d40a736860938570fbb"
CHROME_VERSION="158.0.8127.36"
DIR="${PAPER_MOTION_RUNTIME_DIR:-./.paper-motion-runtime}"
mkdir -p "$DIR" && cd "$DIR"
npm init -y >/dev/null
npm install --no-audit --no-fund "hyperframes@${HF_VERSION}" "gsap@${GSAP_VERSION}" puppeteer-core
CHROME_PATH="$(npx --yes @puppeteer/browsers install "chrome-headless-shell@${CHROME_VERSION}" --path ./chrome | awk '{print $2}' | tail -1)"
got="$(sha256sum node_modules/gsap/dist/gsap.min.js | cut -d' ' -f1)"
if [ "$got" != "$GSAP_SHA256" ]; then echo "GSAP 해시 불일치: $got" >&2; exit 1; fi
test -x "$CHROME_PATH" || { echo "chrome-headless-shell 없음: $CHROME_PATH" >&2; exit 1; }
cat <<ENV
export PAPER_MOTION_HF_CLI="$PWD/node_modules/hyperframes/bin/hyperframes.mjs"
export PAPER_MOTION_GSAP="$PWD/node_modules/gsap/dist/gsap.min.js"
export PAPER_MOTION_PUPPETEER="$PWD/node_modules/puppeteer-core"
export PAPER_MOTION_CHROME="$CHROME_PATH"
ENV
