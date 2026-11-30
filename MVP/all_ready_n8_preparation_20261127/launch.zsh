cd "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD/src:$PWD/../MVP/checker_fixes_2026-11-26/test_dependencies"
export NLTL_PY="/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2-env/bin/python"
export NLTL_ENV_FILE="/Users/sadisfaction570/Desktop/Journal 1/env/NLTL_v2.env"
export NLTL_ALLOW_MODEL_CALLS=YES
NLTL_LAUNCHER="/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/all_ready_n8_preparation_20261127/all_ready_n8.py"
"$NLTL_PY" -u "$NLTL_LAUNCHER" verify &&
/usr/bin/caffeinate -is "$NLTL_PY" -u "$NLTL_LAUNCHER" launch \
  --run-id GPTOSS_ALL_READY20_N8_20261127_01 \
  --max-candidates 8 \
  --allow-model-calls
