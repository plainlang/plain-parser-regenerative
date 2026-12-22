#!/bin/bash
# Prepares the environment the conformance runs attach to.
#
# Usage: prepare_environment_python.sh <build_folder>
#   <build_folder>  the renderer's code folder; read-only.
#
# Stages <build_folder> (without .venv and .git) at /tmp/python_code_<name> and
# makes sure the venv /tmp/python_venv_<name> holds an editable install of it,
# where <name> is the folder's last path part, an underscore and the first 12 hex
# characters of the sha256 of its absolute path:
# the venv is reused while the sha256 of pyproject.toml matches its stamp, and
# rebuilt with `pip install -e .[dev]` otherwise. run_unittests_python.sh uses the
# same two paths. Both are left in place; nothing is deleted on exit.
#
# Exit codes: 0 success; 69 for every failure (bad usage, missing toolchain, cannot
# enter the working folder, venv or install failure).

UNRECOVERABLE_ERROR_EXIT_CODE=69
PYTHON_CMD="${PYTHON_CMD:-python3}"
START_TIME=$(date +%s.%N)

banner() { printf '\n===== %s =====\n' "$1"; }

banner "[1/6] Toolchain check"
if ! command -v "$PYTHON_CMD" >/dev/null 2>&1; then
  echo "Error: '$PYTHON_CMD' not found on PATH ($PATH)."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Python: $(command -v "$PYTHON_CMD")"
"$PYTHON_CMD" --version
if ! "$PYTHON_CMD" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "Error: Python 3.11 or later is required."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi

banner "[2/6] Argument validation"
if [ -z "$1" ] || [ ! -d "$1" ]; then
  echo "Error: build folder '${1:-}' missing or not a directory."
  echo "Usage: $0 <build_folder>"
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
SOURCE_FOLDER="$(cd "$1" && pwd)"
STAGING_NAME="$(basename "$SOURCE_FOLDER")_$(printf '%s' "$SOURCE_FOLDER" | sha256sum | cut -c1-12)"
echo "Build folder: $SOURCE_FOLDER"

banner "[3/6] Working directory setup"
WORKING_FOLDER="/tmp/python_code_$STAGING_NAME"
VENV_DIR="/tmp/python_venv_$STAGING_NAME"
echo "Working folder: $WORKING_FOLDER"
echo "Venv: $VENV_DIR"
rm -rf "$WORKING_FOLDER"
mkdir -p "$WORKING_FOLDER"

banner "[4/6] Copy the build"
for entry in "$SOURCE_FOLDER"/* "$SOURCE_FOLDER"/.[!.]*; do
  [ -e "$entry" ] || continue
  case "$(basename "$entry")" in .venv|.git) continue ;; esac
  echo "+ cp -R $entry $WORKING_FOLDER/"
  cp -R "$entry" "$WORKING_FOLDER"/ || exit $UNRECOVERABLE_ERROR_EXIT_CODE
done

banner "[5/6] Enter the working directory"
cd "$WORKING_FOLDER" 2>/dev/null
if [ $? -ne 0 ]; then
  echo "Error: cannot enter '$WORKING_FOLDER'."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Now in: $(pwd)"

banner "[6/6] Reuse or install the venv"
if [ ! -f pyproject.toml ]; then
  echo "Error: pyproject.toml not found in $(pwd)."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
STAMP_FILE="$VENV_DIR/.pyproject.sha256"
PYPROJECT_HASH="$(sha256sum pyproject.toml | cut -d' ' -f1)"
echo "pyproject.toml sha256: $PYPROJECT_HASH"
if [ -x "$VENV_DIR/bin/python" ] && [ -f "$STAMP_FILE" ] && [ "$(cat "$STAMP_FILE")" = "$PYPROJECT_HASH" ]; then
  echo "Stamp matches; reusing the venv."
else
  echo "No matching stamp; installing."
  rm -rf "$VENV_DIR"
  echo "+ $PYTHON_CMD -m venv $VENV_DIR"
  "$PYTHON_CMD" -m venv "$VENV_DIR" || exit $UNRECOVERABLE_ERROR_EXIT_CODE
  echo "+ $VENV_DIR/bin/pip install --upgrade pip"
  "$VENV_DIR/bin/pip" install --upgrade pip || exit $UNRECOVERABLE_ERROR_EXIT_CODE
  echo "+ $VENV_DIR/bin/pip install -e .[dev]"
  if ! "$VENV_DIR/bin/pip" install -e ".[dev]"; then
    echo "Error: 'pip install -e .[dev]' failed in $(pwd) (PATH=$PATH)."
    exit $UNRECOVERABLE_ERROR_EXIT_CODE
  fi
  echo "$PYPROJECT_HASH" > "$STAMP_FILE"
fi

END_TIME=$(date +%s.%N)
DURATION=$(awk "BEGIN {printf \"%.2f\", $END_TIME - $START_TIME}")
echo
echo "Summary: python, working folder $WORKING_FOLDER, venv $VENV_DIR, ${DURATION}s, exit code 0"
exit 0
