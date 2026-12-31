#!/bin/sh
export PYTHONPATH="/app/lib/python3/site-packages:${PYTHONPATH:-}"
exec python3 -m bicicad.gui_app "$@"
