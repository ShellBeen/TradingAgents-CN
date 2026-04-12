#!/usr/bin/env bash

set -u

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"
FOUND_ANY=0

print_info() {
    printf '[stop_all] %s\n' "$1"
}

print_error() {
    printf '[stop_all] 错误: %s\n' "$1" >&2
}

stop_pid() {
    local pid="$1"
    local name="$2"

    if ! kill -0 "$pid" 2>/dev/null; then
        return 0
    fi

    print_info "停止 $name 进程 PID=$pid ..."
    kill "$pid" 2>/dev/null || true

    sleep 1

    if kill -0 "$pid" 2>/dev/null; then
        kill -9 "$pid" 2>/dev/null || true
    fi
}

stop_port() {
    local port="$1"
    local name="$2"
    local pids=""
    local pid=""

    if ! command -v lsof >/dev/null 2>&1; then
        print_error "当前系统缺少 lsof，无法按端口停止服务。"
        exit 1
    fi

    pids="$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null | sort -u || true)"
    if [ -z "$pids" ]; then
        print_info "$name 未监听端口 $port，跳过。"
        return 0
    fi

    FOUND_ANY=1
    for pid in $pids; do
        stop_pid "$pid" "$name"
    done
}

main() {
    if [ ! -d "$ROOT_DIR" ]; then
        print_error "项目目录不存在: $ROOT_DIR"
        exit 1
    fi

    print_info "项目根目录: $ROOT_DIR"
    stop_port "$FRONTEND_PORT" "前端"
    stop_port "$BACKEND_PORT" "后端"

    if [ "$FOUND_ANY" -eq 0 ]; then
        print_info "没有检测到需要关闭的前后端服务。"
    else
        print_info "关闭完成。"
    fi
}

main "$@"
