# Source me: `source scripts/env.sh`
export JAVA="${JAVA:-/opt/homebrew/opt/openjdk@21/bin/java}"
export PATH="$(dirname "$JAVA"):$PATH"
if [ -f .venv/bin/activate ]; then source .venv/bin/activate; fi
# Use the venv interpreter by path: a shell alias for `python` can shadow it.
export PYTHON="${PYTHON:-${VIRTUAL_ENV:+$VIRTUAL_ENV/bin/python}}"
export PYTHON="${PYTHON:-$(command -v python3)}"
