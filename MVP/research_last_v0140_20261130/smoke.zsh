set -o pipefail
cd "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/research_last_v0140_20261130/project" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD/src:/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/checker_fixes_2026-11-26/test_dependencies"
export NLTL_ENV_FILE="/Users/sadisfaction570/Desktop/Journal 1/env/NLTL_v2.env"
export NLTL_ALLOW_MODEL_CALLS=YES
/usr/bin/caffeinate -is "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2-env/bin/python" -u "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/research_last_v0140_20261130/run.py" smoke 2>&1 | tee -a "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/research_last_v0140_20261130/smoke_console.log"
