'把宿主 follow 收进阅读模型。同进程直接迭代服务，不走连接'
from __future__ import annotations
from collections.abc import Callable as 可调用
from threading import Thread as 线程
from typing import TYPE_CHECKING as 仅类型检查
from .确认 import 安装确认
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .服务 import 会话状态服务
    from .状态 import 界面会话状态

__all__=['安装阅读']

def 安装阅读(上下文:上下文,状态:界面会话状态,宿主阅读:会话状态服务):
    '访问在 follow 里按会话过滤。本树没有 whenAccess，不按授予开关整条流'
    阅读=状态.阅读
    安装确认(上下文,上下文.sessions,阅读)
    def 消费():
        '基线替换整份，变更只收一条。失败则停止写入并等下一代表'
        try:
            for 帧 in 宿主阅读.follow():
                if 帧['type']=='baseline':
                    阅读.替换(帧['items'])
                elif 帧['type']=='changed':
                    阅读.接受(帧['state'])
        except Exception as 错误:
            阅读.断开()
            上下文.日志.警告('ui-session-status: 提醒没能同步，重新加载页面后再连接',错误)
    线=线程(target=消费,daemon=True)#跟随读取堵在条件变量上，进程退出不等它
    线.start()
    def 拆流()->可调用:
        '叫醒阅读线程并禁止再写'
        def 拆():
            '结束跟随。已经在队列里的帧被丢掉'
            宿主阅读.停止跟随()
            阅读.断开()
        return 拆
    上下文.副作用(拆流,'session-status: reading follow')
