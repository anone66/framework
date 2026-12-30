#!/usr/bin/env bash
# 可裁剪的一键验证门禁脚本模板（按项目实际技术栈删减或取消注释）
set -euo pipefail

PASS=0
FAIL=0

run_stage() {
  local name="$1"
  local cmd="$2"
  echo ""
  echo "================ [Stage] ${name} ================"
  if bash -lc "${cmd}"; then
    echo "[PASS] ${name}"
    PASS=$((PASS + 1))
  else
    echo "[FAIL] ${name}"
    FAIL=$((FAIL + 1))
    exit 1
  fi
}

# 示例：按需启用对应项目的真实命令
# run_stage "1. Backend Build & Test" "mvn test"
# run_stage "2. Frontend Typecheck"   "npm --prefix frontend run typecheck"
# run_stage "3. Frontend Lint"        "npm --prefix frontend run lint"
# run_stage "4. Frontend Test"        "npm --prefix frontend run test"
# run_stage "5. Frontend Build"       "npm --prefix frontend run build"
# run_stage "6. Security Quick Scan"  "! grep -rnE 'v-html|localStorage\.setItem.*token' frontend/src"

echo ""
echo "================ SUMMARY ================"
echo "Passed stages: ${PASS}, Failed: ${FAIL}"
echo "OVERALL VERDICT: PASS"
