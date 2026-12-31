'谁可以分叉、在哪条边界上分叉、孩子跑在哪条上限下'
from __future__ import annotations
lazy import datetime
lazy from dataclasses import dataclass as 数据类
lazy from .共享工具 import 共享工具名
__all__=['只读分叉上限','可写分叉上限','分叉上限规格','分叉决定','分叉请求','决定分叉','判断已过期']

只读拒绝能力=(
    'bash','pwsh','cua','plugin_manager',
    'schedule_create','schedule_list','schedule_delete','schedule_update',
    'write','edit','settings-write','credentials','plugin-self-modification',
    'subagent','workspace-write','share-management',
)

@数据类(frozen=True)
class 分叉上限规格:
    '这一档允许哪些工具，以及明确拒绝的能力'
    允许工具:object
    拒绝能力:object

@数据类(frozen=True)
class 分叉决定:
    '允许，或带稳定码的拒绝。边界只在允许这次分叉时有'
    允许:bool
    拒绝码:object=None
    说明:object=None
    边界序号:object=None

@数据类(frozen=True)
class 分叉请求:
    '判定要看的分享、源会话、请求键和可选边界'
    分享号:str
    源会话号:str
    请求键:str
    边界序号:object=None

只读分叉上限=分叉上限规格(共享工具名('view'),只读拒绝能力)
可写分叉上限=分叉上限规格(
    共享工具名('write'),
    tuple(名字 for 名字 in 只读拒绝能力 if 名字 not in ('write','edit')),
)

def 决定分叉(分享:object,请求:分叉请求,现在:int|float)->分叉决定:
    '允许时带上边界。拒绝带稳定码'
    if 分享 is None or 分享.shareId!=请求.分享号:
        return 分叉决定(False,'share-not-found','分享未登记')
    if 分享.stopped:
        return 分叉决定(False,'share-stopped','share is stopped')
    if 判断已过期(分享.expiresAt,现在):
        return 分叉决定(False,'share-expired','share has expired')
    if not 分享.allowsFork:
        return 分叉决定(False,'fork-not-permitted','所有者不允许分叉这个分享')
    if not 分享.viewerAdmitted:
        return 分叉决定(False,'viewer-not-authorized','查看者不能分叉这个分享')
    if 请求.源会话号!=分享.sessionId:
        return 分叉决定(False,'source-session-mismatch','请求的会话不是这个分享承载的会话')
    边界=0 if 请求.边界序号 is None else 请求.边界序号
    return 分叉决定(True,边界序号=边界)

def 判断已过期(到期:object,现在:int|float)->bool:
    '有期限并且已经到了。解析不了的期限不当成过期'
    if 到期 is None:
        return False
    文本=到期[:-1]+'+00:00' if isinstance(到期,str) and 到期.endswith('Z') else 到期
    try:
        时刻=datetime.datetime.fromisoformat(文本)
    except (TypeError,ValueError):
        return False
    if 时刻.tzinfo is None:
        时刻=时刻.replace(tzinfo=datetime.timezone.utc)
    return 时刻.timestamp()*1000<=现在
