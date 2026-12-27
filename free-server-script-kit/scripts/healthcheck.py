#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""网站健康检查：定时探测一组 URL，记录状态码与耗时到日志。

无第三方依赖，Python 3.8+ 直接运行。适合放在免费服务器上用 cron 定时跑。

用法:
    python3 healthcheck.py https://example.com https://example.org
    python3 healthcheck.py --log health.log --timeout 10 https://example.com
    python3 healthcheck.py --self-test   # 本地起临时 HTTP 服务自测，不访问外网

退出码: 全部正常 0；有站点异常 1；参数错误 2。
"""
import argparse
import datetime
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer


def check_url(url, timeout=10):
    """返回 (ok, status_code_or_None, elapsed_seconds, error_or_None)。"""
    start = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "healthcheck/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.read(512)
            elapsed = time.monotonic() - start
            return 200 <= resp.status < 400, resp.status, elapsed, None
    except urllib.error.HTTPError as e:
        return False, e.code, time.monotonic() - start, str(e)
    except Exception as e:  # DNS / 连接 / 超时等
        return False, None, time.monotonic() - start, f"{type(e).__name__}: {e}"


def format_line(url, ok, status, elapsed, error):
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    state = "OK " if ok else "FAIL"
    code = status if status is not None else "-"
    line = f"[{ts}] {state} {code} {elapsed:.2f}s {url}"
    if error:
        line += f"  ({error})"
    return line


def run_checks(urls, timeout, log_path=None):
    all_ok = True
    lines = []
    for url in urls:
        ok, status, elapsed, error = check_url(url, timeout)
        all_ok = all_ok and ok
        lines.append(format_line(url, ok, status, elapsed, error))
    for line in lines:
        print(line)
    if log_path:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return 0 if all_ok else 1


class _OkHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"ok"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # 静默
        pass


def self_test():
    server = HTTPServer(("127.0.0.1", 0), _OkHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        rc = run_checks([f"http://127.0.0.1:{port}/"], timeout=5)
        # 再测一个必然失败的地址（本地未监听端口）
        ok, status, _elapsed, _err = check_url("http://127.0.0.1:1/", timeout=2)
        assert rc == 0, "本地服务检查应成功"
        assert not ok and status is None, "未监听端口应判定失败"
        print("self-test passed")
        return 0
    finally:
        server.shutdown()


def main(argv=None):
    parser = argparse.ArgumentParser(description="网站健康检查")
    parser.add_argument("urls", nargs="*", help="要检查的 URL，可多个")
    parser.add_argument("--timeout", type=float, default=10, help="单站超时秒数（默认 10）")
    parser.add_argument("--log", default=None, help="追加写入的日志文件路径")
    parser.add_argument("--self-test", action="store_true", help="本地自测后退出")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.urls:
        parser.print_usage(sys.stderr)
        print("错误：至少给一个 URL，或用 --self-test", file=sys.stderr)
        return 2
    return run_checks(args.urls, args.timeout, args.log)


if __name__ == "__main__":
    sys.exit(main())
