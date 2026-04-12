#!/usr/bin/env bash

set -u

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRONTEND_DIR="$ROOT_DIR/frontend"
BACKEND_HOST="${BACKEND_HOST:-127.0.0.1}"
FRONTEND_HOST="${FRONTEND_HOST:-127.0.0.1}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"
BACKEND_PID=""
FRONTEND_PID=""
PYTHON_CMD=""
NPM_CMD=""
VITE_CMD=""
ALREADY_CLEANED=0

print_info() {
    printf '[start_all] %s\n' "$1"
}

print_error() {
    printf '[start_all] 错误: %s\n' "$1" >&2
}

find_python() {
    local candidate

    for candidate in \
        "$ROOT_DIR/venv/bin/python" \
        "$ROOT_DIR/.venv/bin/python" \
        "$ROOT_DIR/env/bin/python"
    do
        if [ -x "$candidate" ]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done

    if command -v python3 >/dev/null 2>&1; then
        command -v python3
        return 0
    fi

    if command -v python >/dev/null 2>&1; then
        command -v python
        return 0
    fi

    return 1
}

find_npm() {
    if command -v npm >/dev/null 2>&1; then
        command -v npm
        return 0
    fi

    return 1
}

check_node_version() {
    local version_text version_major

    if ! command -v node >/dev/null 2>&1; then
        print_error "未检测到 Node.js，请先安装 Node.js 18+。"
        exit 1
    fi

    version_text="$(node --version 2>/dev/null || true)"
    version_major="$(printf '%s' "$version_text" | sed 's/^v//' | cut -d '.' -f 1)"

    case "$version_major" in
        ''|*[!0-9]*)
            print_error "无法识别 Node.js 版本: $version_text"
            exit 1
            ;;
    esac

    if [ "$version_major" -lt 18 ]; then
        print_error "Node.js 版本过低，当前为 $version_text，需要 18+。"
        exit 1
    fi
}

check_port_in_use() {
    local port="$1"

    if command -v lsof >/dev/null 2>&1; then
        lsof -tiTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1
        return $?
    fi

    return 1
}

cleanup() {
    if [ "$ALREADY_CLEANED" -eq 1 ]; then
        return
    fi

    ALREADY_CLEANED=1

    if [ -n "$FRONTEND_PID" ] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
        kill "$FRONTEND_PID" 2>/dev/null || true
        sleep 1
        kill -9 "$FRONTEND_PID" 2>/dev/null || true
    fi

    if [ -n "$BACKEND_PID" ] && kill -0 "$BACKEND_PID" 2>/dev/null; then
        kill "$BACKEND_PID" 2>/dev/null || true
        sleep 1
        kill -9 "$BACKEND_PID" 2>/dev/null || true
    fi

    if [ -n "$FRONTEND_PID" ]; then
        wait "$FRONTEND_PID" 2>/dev/null || true
    fi

    if [ -n "$BACKEND_PID" ]; then
        wait "$BACKEND_PID" 2>/dev/null || true
    fi
}

handle_interrupt() {
    printf '\n'
    print_info "收到中断信号，正在停止前后端服务..."
    cleanup
    exit 130
}

start_backend() {
    print_info "启动后端服务..."

    (
        cd "$ROOT_DIR" || exit 1
        export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"
        export HOST="$BACKEND_HOST"
        export PORT="$BACKEND_PORT"
        exec "$PYTHON_CMD" -u -m app
    ) &

    BACKEND_PID=$!
}

start_frontend() {
    print_info "启动前端服务..."

    (
        cd "$FRONTEND_DIR" || exit 1
        exec "$VITE_CMD" --host "$FRONTEND_HOST" --port "$FRONTEND_PORT"
    ) &

    FRONTEND_PID=$!
}

wait_for_process_exit() {
    while true; do
        if [ -n "$BACKEND_PID" ] && ! kill -0 "$BACKEND_PID" 2>/dev/null; then
            wait "$BACKEND_PID"
            return $?
        fi

        if [ -n "$FRONTEND_PID" ] && ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
            wait "$FRONTEND_PID"
            return $?
        fi

        sleep 1
    done
}

main() {
    if [ ! -d "$FRONTEND_DIR" ]; then
        print_error "未找到前端目录: $FRONTEND_DIR"
        exit 1
    fi

    if [ ! -d "$ROOT_DIR/app" ]; then
        print_error "未找到后端目录: $ROOT_DIR/app"
        exit 1
    fi

    if ! PYTHON_CMD="$(find_python)"; then
        print_error "未找到可用的 Python，可先创建并安装项目虚拟环境。"
        exit 1
    fi

    if ! NPM_CMD="$(find_npm)"; then
        print_error "未找到 npm，请先安装 Node.js 18+。"
        exit 1
    fi

    check_node_version

    if ! "$PYTHON_CMD" -c "import fastapi, uvicorn" >/dev/null 2>&1; then
        print_error "当前 Python 环境缺少后端依赖，请先安装后端依赖。"
        print_info "建议使用: $ROOT_DIR/venv/bin/python -m pip install -r requirements.txt"
        exit 1
    fi

    if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
        print_info "检测到前端依赖未安装，开始执行 npm install ..."
        (
            cd "$FRONTEND_DIR" || exit 1
            "$NPM_CMD" install
        ) || exit 1
    fi

    VITE_CMD="$FRONTEND_DIR/node_modules/.bin/vite"
    if [ ! -x "$VITE_CMD" ]; then
        print_error "未找到前端启动文件: $VITE_CMD"
        print_info "可先尝试在 frontend 目录执行 npm install"
        exit 1
    fi

    if check_port_in_use "$BACKEND_PORT"; then
        print_error "后端端口 $BACKEND_PORT 已被占用，请先释放端口后再启动。"
        exit 1
    fi

    if check_port_in_use "$FRONTEND_PORT"; then
        print_error "前端端口 $FRONTEND_PORT 已被占用，请先释放端口后再启动。"
        exit 1
    fi

    print_info "项目根目录: $ROOT_DIR"
    print_info "Python: $PYTHON_CMD"
    print_info "npm: $NPM_CMD"
    print_info "后端地址: http://localhost:$BACKEND_PORT"
    print_info "前端地址: http://localhost:$FRONTEND_PORT"

    start_backend
    sleep 3

    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
        wait "$BACKEND_PID"
        exit $?
    fi

    start_frontend

    print_info "前后端已启动，按 Ctrl+C 可同时停止。"

    wait_for_process_exit
    local exit_code=$?

    if [ "$exit_code" -ne 0 ]; then
        print_error "检测到某个服务异常退出，正在清理其余进程..."
    else
        print_info "检测到某个服务已退出，正在清理其余进程..."
    fi

    cleanup
    exit "$exit_code"
}

trap handle_interrupt INT TERM
trap cleanup EXIT

main "$@"
