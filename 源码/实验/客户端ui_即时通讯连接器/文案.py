'''绑定界面的中文文案：平台名、运行状态、准入、回复的智能体、就绪问题与失败句
上游 locales.ts 是一份多语言字典，这里只留中文
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ..即时通讯连接器 import 异常 as 连接器异常
lazy from .异常 import 即时通讯绑定界面错误
lazy from .数据 import 所有人准入,仅创建者准入,保留名单准入
if 仅类型检查:
    from .数据 import 机器人视图,就绪问题

__all__=['平台名表','问题文表','失败简报','文案工具']

平台名表=frozendict({
    'lark':'飞书 / Lark',
    'qq':'QQ',
})

问题文表=frozendict({
    'credentials':'平台拒绝了应用 ID 或密钥',
    'unpublished':'应用还没有已发布的版本',
    'scopes':'缺少必需的权限',
    'events':'未订阅消息事件',
    'callbacks':'未订阅卡片按钮回调',
    'review':'应用版本正在等待管理员审核，通过后即可使用',
    'unreadable':'暂时无法读取应用配置，权限申请可能仍在等待审批；通过后请重新检查',
})


@数据类(frozen=True)
class 失败简报:
    '一次界面动作失败的中文摘要与可选细节'
    摘要:str
    细节:str|None=None

    @classmethod
    def 从错误(类,错误:object)->失败简报:
        '把连接器异常收成界面文案；认不出的失败保留原文'
        if isinstance(错误,连接器异常.即时通讯连接器配置错误):
            return 类('机器人设置未被接受',None)
        if isinstance(错误,连接器异常.即时通讯连接器冲突):
            return 类('此应用已有机器人',None)
        if isinstance(错误,连接器异常.即时通讯连接器不存在):
            return 类('此机器人已不存在',None)
        if isinstance(错误,连接器异常.即时通讯连接器不可用):
            return 类('平台不可用',None)
        return 类('出了点问题，请重试',str(错误))


class 文案工具:
    '绑定界面文案的唯一取句处'

    @staticmethod
    def 平台名(标识:str)->str:
        '平台 id 的中文名。不认识的平台照原样显示'
        return 平台名表.get(标识,标识)

    @staticmethod
    def 机器人平台名(机器人:机器人视图)->str:
        '机器人所在产品的名字。飞书与 Lark 共用一个平台，产品从选项里读'
        if 机器人.平台!='lark':
            return 文案工具.平台名(机器人.平台)
        if 机器人.选项.获取值('platform')=='lark':
            return 'Lark'
        return '飞书'

    @staticmethod
    def 扫码指引(平台:str)->str:
        '扫这个码之后要做什么。平台自己的英文提示不显示'
        if 平台=='lark':
            return '用手机上的飞书或 Lark App 扫描此码，然后确认创建应用'
        if 平台=='qq':
            return '用手机 QQ 扫描此码，然后确认绑定机器人'
        return '用手机上的平台 App 扫描此码，然后确认'

    @staticmethod
    def 准入文(机器人:机器人视图)->str:
        '这一行上写的准入'
        方案=机器人.准入方案()
        if isinstance(方案,所有人准入):
            return '任何能联系到它的人都可以对话'
        if isinstance(方案,仅创建者准入):
            return '仅创建者可以对话'
        if isinstance(方案,保留名单准入):
            return '仅允许的用户和会话可以对话'
        raise 即时通讯绑定界面错误('无法识别的准入方案：'+type(方案).__name__)

    @staticmethod
    def 智能体文(机器人:机器人视图)->str:
        '谁在回复：预设与服务商/模型，或者还没有'
        派发=机器人.准入.派发
        if 派发 is None:
            return '尚无 Agent 回复'
        return f'{派发.预设} 使用 {派发.服务商}/{派发.模型} 回复'

    @staticmethod
    def 问题文(问题:就绪问题)->str:
        '一条就绪问题的中文句。不认识的码用平台给的英文句'
        return 问题文表.get(问题.码,问题.消息)
