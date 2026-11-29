#!/usr/bin/env bash
# Turnkey modular bootstrapper for Google AI Pro Dashboard (Fleet-Hub v3.0 Pro Edition)
# Adapted from IMYin/google-ultra-maximizer (MIT)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="${HOME}/.local/bin"
WORKSPACE_ROOT="${FLEET_WORKSPACE_ROOT:-}"
PLAN_TIER="pro"

WITH_WHEELS=0
WITH_AGENT_DESKTOP=0
WITH_CORE_SKILLS=0
WITH_MATTPOCOCK=0
START_SERVICE=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --minimal)
      WITH_WHEELS=0
      WITH_AGENT_DESKTOP=0
      WITH_CORE_SKILLS=0
      WITH_MATTPOCOCK=0
      ;;
    --with-wheels)
      WITH_WHEELS=1
      ;;
    --with-agent-desktop)
      WITH_AGENT_DESKTOP=1
      ;;
    --with-skills)
      WITH_CORE_SKILLS=1
      ;;
    --with-mattpocock)
      WITH_MATTPOCOCK=1
      ;;
    --all)
      WITH_WHEELS=1
      WITH_AGENT_DESKTOP=1
      WITH_CORE_SKILLS=1
      ;;
    --workspace)
      shift
      WORKSPACE_ROOT="${1:-}"
      ;;
    --plan)
      shift
      PLAN_TIER="${1:-pro}"
      ;;
    --start-service)
      START_SERVICE=1
      ;;
    -h|--help)
      cat <<'EOF'
Google AI Pro Dashboard (Fleet-Hub Pro Edition) Bootstrapper

Usage:
  ./scripts/bootstrap.sh [options]

Options:
  --minimal             Core CLI (`pro` / `fleet` / `ultra`) + local config only (default)
  --with-wheels         Install core wheels: `agy-lens` (ROI), `antigravity-usage` (5h wakeup), `apprise` (mobile alerts)
  --with-agent-desktop  Install `vercel-labs/agent-desktop` (macOS AX desktop automation)
  --with-skills         Install dashboard skills (`ultra-quota-advisor`, `gemini-web-research`) into ~/.agents/skills
  --with-mattpocock     Opt-in install curated `mattpocock/skills` (disabled by default to avoid overriding local rules)
  --all                 Equivalent to `--with-wheels --with-agent-desktop --with-skills`
  --workspace <path>    Override workspace root (default: parent dir if inside agyProject, else ~/workspace)
  --plan <pro|ultra>    Set default PLAN_TIER in secrets.env (default: pro)
  --start-service       Install and start background daemon (launchd / systemd)
  -h, --help            Show this help message
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $1 (use --help)" >&2
      exit 1
      ;;
  esac
  shift
done

if [ -z "${WORKSPACE_ROOT}" ]; then
  if [ "$(basename "$(dirname "${REPO_ROOT}")")" = "agyProject" ]; then
    WORKSPACE_ROOT="$(dirname "${REPO_ROOT}")"
  elif [ "${REPO_ROOT%/*/*}" != "${REPO_ROOT}" ] && [ "$(basename "$(dirname "${REPO_ROOT}")")" = "tools" ]; then
    WORKSPACE_ROOT="$(dirname "$(dirname "${REPO_ROOT}")")"
  else
    WORKSPACE_ROOT="${HOME}/workspace"
  fi
fi

echo "==> Checking prerequisites (Python >= 3.11, git)..."
PYTHON_BIN=""
for cand in \
  python3.13 \
  python3.12 \
  python3.11 \
  "${HOME}/.local/bin/python3.13" \
  "${HOME}/.local/bin/python3.12" \
  "${HOME}/.local/bin/python3.11" \
  /opt/homebrew/bin/python3.13 \
  /opt/homebrew/bin/python3.12 \
  /opt/homebrew/bin/python3.11 \
  /opt/homebrew/bin/python3 \
  python3
do
  if command -v "${cand}" >/dev/null 2>&1; then
    if "${cand}" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      PYTHON_BIN="$(command -v "${cand}")"
      break
    fi
  fi
done
if [ -z "${PYTHON_BIN}" ]; then
  echo "Error: Python >= 3.11 is required (found $(python3 --version 2>/dev/null || echo none))." >&2
  exit 1
fi
echo "    Python $("${PYTHON_BIN}" -c 'import sys; print(sys.version.split()[0])') OK (${PYTHON_BIN})"
command -v git >/dev/null 2>&1 || { echo "Error: git is required." >&2; exit 1; }

echo "==> Linking CLI binaries (pro, fleet, ultra) into ${BIN_DIR}..."
mkdir -p "${BIN_DIR}"
chmod +x "${REPO_ROOT}/bin/fleet"
ln -sf "${REPO_ROOT}/bin/fleet" "${BIN_DIR}/pro"
ln -sf "${REPO_ROOT}/bin/fleet" "${BIN_DIR}/fleet"
ln -sf "${REPO_ROOT}/bin/fleet" "${BIN_DIR}/ultra"

export FLEET_WORKSPACE_ROOT="${WORKSPACE_ROOT}"
export PLAN_TIER="${PLAN_TIER}"
echo "==> Initializing workspace & config (${WORKSPACE_ROOT}, plan=${PLAN_TIER})..."
"${BIN_DIR}/pro" init

VENDOR_DIR="${WORKSPACE_ROOT}/tools/vendor"
NPM_PREFIX="${WORKSPACE_ROOT}/tools/npm-global"

if [ "${WITH_WHEELS}" -eq 1 ]; then
  echo "==> Installing core open-source wheels (agy-lens, antigravity-usage, apprise)..."
  mkdir -p "${VENDOR_DIR}" "${NPM_PREFIX}"

  if [ ! -d "${VENDOR_DIR}/agy-lens/.git" ]; then
    git clone --depth 1 https://github.com/Aoike123/agy-lens.git "${VENDOR_DIR}/agy-lens" || \
      echo "  [warn] agy-lens clone failed."
  fi
  if [ -d "${VENDOR_DIR}/agy-lens" ]; then
    mkdir -p "${HOME}/.gemini/config/plugins"
    ln -sfn "${VENDOR_DIR}/agy-lens" "${HOME}/.gemini/config/plugins/agy-lens"
    chmod +x "${VENDOR_DIR}/agy-lens/bin/cli.mjs"
    ln -sf "${VENDOR_DIR}/agy-lens/bin/cli.mjs" "${BIN_DIR}/agy-lens"
  fi

  if command -v npm >/dev/null 2>&1; then
    npm install -g --prefix "${NPM_PREFIX}" antigravity-usage || \
      echo "  [warn] antigravity-usage install failed."
    [ -x "${NPM_PREFIX}/bin/antigravity-usage" ] && ln -sf "${NPM_PREFIX}/bin/antigravity-usage" "${BIN_DIR}/antigravity-usage"
  else
    echo "  [skip] npm not found; install Node.js >= 18 for antigravity-usage."
  fi

  if command -v uv >/dev/null 2>&1; then
    uv tool install apprise || true
  elif command -v pip3 >/dev/null 2>&1; then
    pip3 install --user apprise || true
  fi
fi

if [ "${WITH_AGENT_DESKTOP}" -eq 1 ]; then
  echo "==> Installing vercel-labs/agent-desktop..."
  mkdir -p "${NPM_PREFIX}"
  if command -v npm >/dev/null 2>&1; then
    npm install -g --prefix "${NPM_PREFIX}" agent-desktop || \
      echo "  [warn] agent-desktop install failed."
    [ -x "${NPM_PREFIX}/bin/agent-desktop" ] && ln -sf "${NPM_PREFIX}/bin/agent-desktop" "${BIN_DIR}/agent-desktop"
  else
    echo "  [skip] npm not found; install Node.js >= 18 for agent-desktop."
  fi
fi

if [ "${WITH_CORE_SKILLS}" -eq 1 ]; then
  echo "==> Installing dashboard skills into ~/.agents/skills (non-destructive)..."
  SKILLS_TARGET="${HOME}/.agents/skills"
  mkdir -p "${SKILLS_TARGET}"
  for skill_name in ultra-quota-advisor gemini-web-research; do
    if [ -d "${REPO_ROOT}/skills/${skill_name}" ]; then
      rm -rf "${SKILLS_TARGET:?}/${skill_name}"
      cp -R "${REPO_ROOT}/skills/${skill_name}" "${SKILLS_TARGET}/${skill_name}"
    fi
  done
fi

if [ "${WITH_MATTPOCOCK}" -eq 1 ]; then
  echo "==> Opt-in installing curated mattpocock/skills..."
  SKILLS_TARGET="${HOME}/.agents/skills"
  mkdir -p "${VENDOR_DIR}" "${SKILLS_TARGET}"
  if [ ! -d "${VENDOR_DIR}/mattpocock-skills/.git" ]; then
    git clone --depth 1 https://github.com/mattpocock/skills.git "${VENDOR_DIR}/mattpocock-skills" || true
  fi
  if [ -d "${VENDOR_DIR}/mattpocock-skills/skills" ]; then
    for rel in engineering/diagnosing-bugs engineering/code-review engineering/codebase-design engineering/tdd; do
      src="${VENDOR_DIR}/mattpocock-skills/skills/${rel}"
      name="$(basename "${rel}")"
      if [ -d "${src}" ]; then
        rm -rf "${SKILLS_TARGET:?}/${name}"
        cp -R "${src}" "${SKILLS_TARGET}/${name}"
      fi
    done
  fi
fi

if [ "${START_SERVICE}" -eq 1 ]; then
  echo "==> Installing and starting background daemon..."
  "${BIN_DIR}/pro" service install
fi

echo "==> Running doctor check..."
"${BIN_DIR}/pro" doctor
echo ""
echo "Done! Next steps:"
echo "  1. Start foreground cockpit : pro daemon (open http://127.0.0.1:7788)"
echo "  2. Run Colab safely         : pro colab-run --dry-run <script.py>"
echo "  3. Switch Google account    : pro switch-account --plan pro"
echo "  4. Add '${BIN_DIR}' to PATH if not already present."
