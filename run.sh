#!/usr/bin/env sh
set -eu

APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

fail() {
    printf '\n%s\n' "$1" >&2
    if [ -t 0 ]; then
        printf 'Nhấn Enter để đóng cửa sổ...'
        read -r _ || true
    fi
    exit 1
}

if [ -x "$APP_DIR/.venv/bin/python" ]; then
    APP_PYTHON="$APP_DIR/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    APP_PYTHON=$(command -v python3)
else
    fail 'Không tìm thấy Python 3. Hãy cài Python 3 rồi chạy lại.'
fi

if ! "$APP_PYTHON" -c 'import streamlit' >/dev/null 2>&1; then
    fail "Chưa có Streamlit trong môi trường Python. Cài các gói bằng: \"$APP_PYTHON\" -m pip install -r requirements.txt"
fi

cd "$APP_DIR"
exec "$APP_PYTHON" -m streamlit run "$APP_DIR/app.py" --server.address=127.0.0.1
