'宿主进程事实：进程语言的提醒语言、进程时区名。两者都只在插件加载时各取一次'
from __future__ import annotations
lazy import locale
lazy from datetime import datetime as 日期时间,timezone as 时区类
lazy from .异常 import 最新提醒错误
lazy from .提醒 import 由区域标签得语言

def 进程语言()->str:
    '进程语言的提醒语言。进程区域缺席或不在八种条目里时，按上游规则落到英文'
    区域=locale.getlocale()[0]#Linux 常是 zh_CN.UTF-8，Windows 可能给出冗长的系统区域名
    return 由区域标签得语言(区域)

def 进程时区名()->str:
    '进程所在时区的 IANA 名。系统不给带 key 的时区对象就抛，不退回任何默认'
    键=getattr(日期时间.now(时区类.utc).astimezone().tzinfo,'key',None)#从带时区的 UTC 取系统时区
    if isinstance(键,str) and len(键)>0:
        return 键
    消息='latest-reminder：无法解析系统时区'
    raise 最新提醒错误(消息)
