set -o pipefail
cd "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD/src:$PWD/../MVP/checker_fixes_2026-11-26/test_dependencies"
NLTL_PY="/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2-env/bin/python"
NLTL_EVALUATION_OUT="$PWD/outputs/experiments/GPTOSS_EXPANDED_N8_20261127_01"
if [[ ! -d "$NLTL_EVALUATION_OUT" ]]; then
  print -u2 "The prepared experiment has not been launched."
  exit 1
fi
/usr/bin/caffeinate -is "$NLTL_PY" -u \
  "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/expanded_n8_preparation_20261127/expanded_n8.py" \
  evaluate --run-id GPTOSS_EXPANDED_N8_20261127_01 \
  2>&1 | tee -a "$NLTL_EVALUATION_OUT/offline_evaluation.log"
