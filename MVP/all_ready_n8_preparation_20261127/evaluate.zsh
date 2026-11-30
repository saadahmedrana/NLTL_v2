cd "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD/src:$PWD/../MVP/checker_fixes_2026-11-26/test_dependencies"
NLTL_PY="/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2-env/bin/python"
/usr/bin/caffeinate -is "$NLTL_PY" -u \
  "/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/all_ready_n8_preparation_20261127/all_ready_n8.py" \
  evaluate --run-id GPTOSS_ALL_READY20_N8_20261127_01
