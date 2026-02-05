#!/bin/bash
export LIBGL_ALWAYS_SOFTWARE=1
export GALLIUM_DRIVER=llvmpipe
export DISPLAY=${DISPLAY:-:0}
cd "$(dirname "$0")"
python main.py --mode desktop "$@"
