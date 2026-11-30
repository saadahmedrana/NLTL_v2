set -o pipefail
cd "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/capacity_retry_20261128/project" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD/src:/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/checker_fixes_2026-11-26/test_dependencies"
NLTL_PY="/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2-env/bin/python"
NLTL_EVALUATION_OUT="$PWD/outputs/experiments/GPTOSS_CAPACITY_RETRY_N8_20261128_01"
if [[ ! -d "$NLTL_EVALUATION_OUT" ]]; then
  print -u2 "The prepared experiment has not been launched."
  exit 1
fi
/usr/bin/caffeinate -is "$NLTL_PY" -u \
  "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/capacity_retry_20261128/expanded_n8.py" \
  evaluate --run-id GPTOSS_CAPACITY_RETRY_N8_20261128_01 \
  2>&1 | tee -a "$NLTL_EVALUATION_OUT/offline_evaluation.log"
