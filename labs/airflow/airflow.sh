#!/bin/sh
# Chạy Airflow trong môi trường riêng, tách khỏi dbt để tránh xung đột dependency.
#   ./airflow.sh              mở web UI và scheduler tại http://localhost:8089
#   ./airflow.sh dags list    chạy lệnh airflow bất kỳ
set -eu
cd "$(dirname "$0")"
VERSION=3.4.1
PYTHON=3.13
if [ ! -x .venv/bin/airflow ]; then
    uv venv --python "$PYTHON" .venv
    uv pip install --python .venv/bin/python "apache-airflow==$VERSION" \
        --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-$VERSION/constraints-$PYTHON.txt"
fi
export AIRFLOW_HOME="$PWD/home"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__API__HOST=127.0.0.1
export AIRFLOW__API__PORT=8089
export AIRFLOW__CORE__EXECUTION_API_SERVER_URL=http://localhost:8089/execution/
export PATH="$PWD/.venv/bin:$PATH"
[ $# -gt 0 ] || set -- standalone
exec airflow "$@"
