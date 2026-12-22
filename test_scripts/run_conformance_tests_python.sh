#!/bin/bash
# Conformance tests for the regenerated Python plain_parser package (activate-only variant).
#
# Usage: run_conformance_tests_python.sh <build_folder> <conformance_tests_folder>
#   <build_folder>              the renderer's code folder; read-only.
#   <conformance_tests_folder>  one functional spec's conformance tests; read-only.
#
# prepare_environment_python.sh must have run for the same <build_folder>: it stages the
# code at /tmp/python_code_<name> and installs it editable into the venv
# /tmp/python_venv_<name>, stamped with the sha256 of pyproject.toml. <name> is the
# folder's last path part, an underscore and the first 12 hex characters of the sha256
# of its absolute path. This script
# only verifies and uses them, and never deletes them.
#
# Pass: pytest runs twice, with PYTHONHASHSEED=0 and with a random seed it prints; under
# each, the summary line shows at least one passed test and no failed, error or skipped test. Exit codes: 69 bad invocation, missing toolchain, missing prepared
# environment; 1 no tests ran or the pass criteria failed
# with pytest exiting 0; otherwise pytest's own exit code.
#
# Departures from plain-forge's implement-conformance-testing-script, on purpose:
# - The folders are named after the build folder's full path, not its last part: every
#   module's build folder is `code`, so `/tmp/python_code` would be shared by every module
#   and every worktree, two renders running at once included.
# - The venv lives beside the working folder, not in it, because the unit-test script
#   recopies the working folder on every run and would delete it.
# - pytest runs under two hash seeds, and a skipped test fails the run.

UNRECOVERABLE_ERROR_EXIT_CODE=69
PYTHON_CMD="${PYTHON_CMD:-python3}"

banner() { printf '\n===== %s (activate-only) =====\n' "$1"; }

banner "[1/7] Toolchain check"
if ! command -v "$PYTHON_CMD" >/dev/null 2>&1; then
  echo "Error: '$PYTHON_CMD' not found on PATH ($PATH)."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Python: $(command -v "$PYTHON_CMD")"
"$PYTHON_CMD" --version

banner "[2/7] Argument validation"
if [ -z "$1" ] || [ -z "$2" ]; then
  echo "Error: two arguments are required."
  echo "Usage: $0 <build_folder> <conformance_tests_folder>"
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi

banner "[3/7] Resolve the conformance tests folder"
case "$2" in
  /*) CONFORMANCE_TESTS_FOLDER="$2" ;;
  *) CONFORMANCE_TESTS_FOLDER="$(pwd)/$2" ;;
esac
if [ ! -d "$CONFORMANCE_TESTS_FOLDER" ]; then
  echo "Error: conformance tests folder '$CONFORMANCE_TESTS_FOLDER' does not exist."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Build folder: $1"
echo "Conformance tests folder: $CONFORMANCE_TESTS_FOLDER"

banner "[4/7] Verify the prepared environment"
SOURCE_FOLDER="$(cd "$1" 2>/dev/null && pwd)"
if [ -z "$SOURCE_FOLDER" ]; then
  echo "Error: build folder '$1' does not exist."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
STAGING_NAME="$(basename "$SOURCE_FOLDER")_$(printf '%s' "$SOURCE_FOLDER" | sha256sum | cut -c1-12)"
WORKING_FOLDER="/tmp/python_code_$STAGING_NAME"
VENV_DIR="/tmp/python_venv_$STAGING_NAME"
echo "Working folder: $WORKING_FOLDER"
echo "Venv: $VENV_DIR"
if [ ! -d "$WORKING_FOLDER" ] || [ ! -x "$VENV_DIR/bin/python" ] || [ ! -f "$VENV_DIR/.pyproject.sha256" ]; then
  echo "Error: prepared environment missing - did you run prepare_environment_python.sh $1 first?"
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi

banner "[5/7] Enter the working directory"
cd "$WORKING_FOLDER" 2>/dev/null
if [ $? -ne 0 ]; then
  echo "Error: cannot enter '$WORKING_FOLDER'."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Now in: $(pwd)"

banner "[6/7] Activate the prepared venv"
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
if [ $? -ne 0 ]; then
  echo "Error: could not activate $VENV_DIR."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "VIRTUAL_ENV: $VIRTUAL_ENV"

banner "[7/7] Run the conformance tests (two hash seeds)"
# Nothing may be written next to the tests: no bytecode, no pytest cache.
export PYTHONDONTWRITEBYTECODE=1
TEST_COMMAND=(python -m pytest "$CONFORMANCE_TESTS_FOLDER" -v -p no:cacheprovider
  --rootdir "$CONFORMANCE_TESTS_FOLDER" --basetemp "$WORKING_FOLDER/.pytest_tmp")
RANDOM_SEED=$(( (RANDOM << 15 | RANDOM) % 4294967295 + 1 ))

# Runs pytest under one PYTHONHASHSEED and applies the pass criteria; sets run_exit_code.
run_with_seed() {
  local seed="$1"
  echo
  echo "+ PYTHONHASHSEED=$seed ${TEST_COMMAND[*]}"
  local output
  output="$(PYTHONHASHSEED="$seed" "${TEST_COMMAND[@]}" 2>&1)"
  run_exit_code=$?
  echo "$output"
  local summary passed
  summary="$(printf '%s\n' "$output" | grep -E '^=+ .* in [0-9.]+s' | tail -n 1)"
  echo
  echo "pytest summary (PYTHONHASHSEED=$seed): ${summary:-<none>}"
  passed="$(printf '%s' "$summary" | grep -oE '[0-9]+ passed' | grep -oE '[0-9]+')"
  if [ -z "$passed" ] || [ "$passed" -eq 0 ]; then
    echo "Error: no conformance test passed in $CONFORMANCE_TESTS_FOLDER (PYTHONHASHSEED=$seed)."
    if [ $run_exit_code -eq 0 ] || [ $run_exit_code -eq 5 ]; then run_exit_code=1; fi
  elif printf '%s' "$summary" | grep -qE '[0-9]+ (failed|errors?|skipped)'; then
    echo "Error: the summary reports failed, error or skipped tests (PYTHONHASHSEED=$seed)."
    [ $run_exit_code -eq 0 ] && run_exit_code=1
  fi
}

echo "Seeds: 0 and $RANDOM_SEED"
run_with_seed 0
exit_code=$run_exit_code
run_with_seed "$RANDOM_SEED"
[ $exit_code -eq 0 ] && exit_code=$run_exit_code

if [ $exit_code -ne 0 ]; then
  echo
  echo "Failed run, to repeat it by hand:"
  echo "  cd $WORKING_FOLDER && source $VENV_DIR/bin/activate && PYTHONHASHSEED=<seed> ${TEST_COMMAND[*]}"
  echo "  PATH=$PATH"
  echo "  VIRTUAL_ENV=${VIRTUAL_ENV:-}"
  echo "  PYTHONPATH=${PYTHONPATH:-}"
fi

echo
echo "Summary: activate-only, seeds 0 and $RANDOM_SEED, '${TEST_COMMAND[*]}' in $WORKING_FOLDER, tests $CONFORMANCE_TESTS_FOLDER, exit code $exit_code"
exit $exit_code
