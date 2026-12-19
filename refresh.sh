#!/bin/sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
: "${DATABASE_URL:?Set a dedicated PostgreSQL database}"
python warehouse/download.py
python warehouse/load.py raw "$@"
python warehouse/periods.py
python warehouse/report.py
python bi/build.py
python warehouse/verify.py
