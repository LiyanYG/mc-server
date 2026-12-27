# Free Server Script Kit

> 不绑卡免费服务器跑脚本工具包：平台对比避坑 + 两个零依赖 Python 脚本 + crontab 示例。

想找一台免费的、能长期跑脚本、又不绑卡的服务器？
先看 [COMPARISON.md](COMPARISON.md)：结论是真·云服务器不绑卡长期免费基本不存在，
但 Altare / serv00 这类容器沙盒和共享主机跑脚本完全够用，坑都写清楚了。

## 内容

| 文件 | 说明 |
|---|---|
| `COMPARISON.md` | Altare / serv00 / Oracle 等平台对比、申请要点、保活与封号坑（信息时效 2026-12） |
| `scripts/healthcheck.py` | 网站健康检查：探测 URL 状态码与耗时、写日志，适合 cron 定时跑 |
| `scripts/cron_reminder.py` | 保活提醒：记录心跳日志，临近免费账号保活期限时醒目提醒 |
| `examples/crontab.txt` | crontab 示例：10 分钟健康检查、每日保活心跳、日志截断 |

## 快速开始

脚本零第三方依赖，Python 3.8+ 直接跑：

```bash
# 自测（本地临时服务，不访问外网）
python3 scripts/healthcheck.py --self-test
python3 scripts/cron_reminder.py --self-test

# 检查站点并写日志
python3 scripts/healthcheck.py --log health.log https://example.com

# 保活提醒（日期换成你上次登录面板/SSH 的日期）
python3 scripts/cron_reminder.py --log heartbeat.log --last-login 2026-12-27 --keepalive-days 90
```

挂到服务器定时任务见 `examples/crontab.txt`（路径改成你自己的，
先手动跑通再挂 cron）。

## 注意

- 脚本心跳不等于登录保活：serv00 这类 90 天不登录删号的，
  该登面板/SSH 时还是要登，提醒脚本只是帮你别忘。
- 免费平台规则变得快，申请前以官网为准；重要数据自己备份。

## License

MIT © 2026 LiyanYG
