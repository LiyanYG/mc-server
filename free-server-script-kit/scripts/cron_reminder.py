#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""保活 / 提醒小脚本：记录一次心跳日志，并提醒免费账号的保活期限。

背景：不少免费服务器要求定期登录保活（如 serv00 每 90 天至少登录一次，
否则删号删数据）。把本脚本挂 cron 每天跑一次，它会在日志里留下心跳，
并在临近保活期限时打印醒目提醒——但注意：脚本心跳不等于登录保活，
该手动登录面板/SSH 时还是要登，本脚本只是提醒你别忘。

用法:
    python3 cron_reminder.py --log heartbeat.log --last-login 2026-12-27 --keepalive-days 90
    python3 cron_reminder.py --self-test

无第三方依赖，Python 3.8+。
"""
import argparse
import datetime
import sys


def days_left(last_login, keepalive_days, today=None):
    today = today or datetime.date.today()
    deadline = last_login + datetime.timedelta(days=keepalive_days)
    return (deadline - today).days, deadline


def build_message(last_login, keepalive_days, today=None):
    left, deadline = days_left(last_login, keepalive_days, today)
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    if left < 0:
        level = "OVERDUE"
        note = f"已超过保活期限 {-left} 天，账号可能已被回收，尽快登录确认！"
    elif left <= 7:
        level = "URGENT"
        note = f"只剩 {left} 天（截止 {deadline}），请尽快登录面板/SSH 保活！"
    elif left <= 30:
        level = "WARN"
        note = f"还剩 {left} 天（截止 {deadline}），记得近期登录一次。"
    else:
        level = "OK"
        note = f"还剩 {left} 天（截止 {deadline}），暂时不用管。"
    return f"[{ts}] [{level}] 上次登录 {last_login}，保活周期 {keepalive_days} 天：{note}"


def self_test():
    today = datetime.date(2026, 12, 27)
    cases = [
        (datetime.date(2026, 12, 27), 90, "OK"),
        (datetime.date(2026, 10, 20), 90, "WARN"),
        (datetime.date(2026, 10, 5), 90, "URGENT"),
        (datetime.date(2026, 9, 1), 90, "OVERDUE"),
    ]
    for last, days, expect in cases:
        msg = build_message(last, days, today=today)
        assert f"[{expect}]" in msg, f"{last} 应为 {expect}，实际：{msg}"
        print(msg)
    print("self-test passed")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="免费账号保活提醒")
    parser.add_argument("--last-login", default=None,
                        help="上次登录日期 YYYY-MM-DD（默认今天）")
    parser.add_argument("--keepalive-days", type=int, default=90,
                        help="保活周期天数（默认 90，如 serv00）")
    parser.add_argument("--log", default=None, help="追加写入的心跳日志路径")
    parser.add_argument("--self-test", action="store_true", help="自测后退出")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.last_login:
        try:
            last = datetime.date.fromisoformat(args.last_login)
        except ValueError:
            print("错误：--last-login 格式应为 YYYY-MM-DD", file=sys.stderr)
            return 2
    else:
        last = datetime.date.today()

    msg = build_message(last, args.keepalive_days)
    print(msg)
    if args.log:
        with open(args.log, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    return 1 if "[OVERDUE]" in msg or "[URGENT]" in msg else 0


if __name__ == "__main__":
    sys.exit(main())
