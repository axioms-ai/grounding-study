#!/usr/bin/env bash
# Run one Grounding Study script with your own API keys in the environment.
# Needs ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY, PERPLEXITY_API_KEY and EXA_API_KEY.
# The counting scripts (count.py, analysis_extra.py) make no API calls and need no keys.
# Usage: ./run.sh count.py
set -euo pipefail
cd "$(dirname "$0")"
exec python3 -u "$@"
