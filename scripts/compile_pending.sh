#!/usr/bin/env bash
# Compile only currently missing expressions, without shell escape. Use one worker by default.
set -eu
work=${1:?usage: scripts/compile_pending.sh WORK_DIRECTORY}
workers=${JOBS:-1}
cd "$work"
find . -maxdepth 1 -type f -name 'ch*.tex' -print0 | xargs -0 -P "$workers" -n1 bash -c 'f="$0"; test -f "${f%.tex}.pdf" && exit 0; pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode "$f" >"$f.terminal" 2>&1 || true'
printf "Compiled PDFs: "
find . -maxdepth 1 -name 'ch*.pdf' | wc -l
