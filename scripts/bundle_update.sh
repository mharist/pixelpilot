#!/usr/bin/env bash
# Makes update.bundle containing commits since tag `synced`. Move tag after pushing.
set -euo pipefail
git bundle create update.bundle synced..main
echo "Send update.bundle; on the other side: git pull update.bundle main && git push"
