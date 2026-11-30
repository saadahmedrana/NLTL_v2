"""Run the frozen batch with an explicit fresh operational recovery smoke ID."""
import sys
import batch

# Attempt01 stopped on a sandbox connection error before any provider response.
# Attempt02 uses identical frozen pipeline and inputs with restored networking.
batch.SMOKE_ID = 'GPTOSS_V0140_SMOKE_N8_20261130_02'
if __name__ == '__main__':
    batch.main()
