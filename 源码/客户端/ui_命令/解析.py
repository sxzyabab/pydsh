'''第一方命令的识别与命令行的切分。

第一方命令是宿主侧实现、客户端只换中文拼写的那几条。上游用 definitionId 认，
菜单与解析都只在这里认一次。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...交互.命令 import 命令描述记录

__all__=['第一方命令','第一方命令表','第一方命令录','命令行工具','第一方定义','拼写别名']


@数据类(frozen=True)
class 第一方命令:
    '一条第一方命令：目录里的名字、菜单上的中文拼写与上游的包名'
    名:str
    拼写:str
    包名:str


第一方命令表=(
    第一方命令('goal','目标','@deepseek-ai/dsh-command-goal'),
    第一方命令('plan','计划','@deepseek-ai/dsh-plan-mode'),
    第一方命令('feedback','反馈','@deepseek-ai/dsh-command-feedback'),
    第一方命令('compact','压缩','@deepseek-ai/dsh-command-compact'),
    第一方命令('permission','权限','@deepseek-ai/dsh-permission-presets'),
    第一方命令('export','导出','@deepseek-ai/dsh-session-log-export'),
)

拼写别名={}
第一方定义={}
for 命令 in 第一方命令表:
    拼写别名[命令.拼写]=命令.名
    第一方定义[命令.名]=命令.包名


class 第一方命令录:
    '按包名或中文拼写查第一方命令'
    @staticmethod
    def 按定义标识(描述符:命令描述记录)->第一方命令|None:
        '按 definitionId 认出第一方命令。对不上则 None'
        定义标识=描述符.定义标识
        if 定义标识 is None:
            return None
        for 命令 in 第一方命令表:
            if 命令.包名==定义标识:
                return 命令
        return None

    @staticmethod
    def 按拼写(拼写:str)->第一方命令|None:
        '按中文拼写认出第一方命令。对不上则 None'
        for 命令 in 第一方命令表:
            if 命令.拼写==拼写:
                return 命令
        return None

    @staticmethod
    def 第一方命令名(描述符:命令描述记录)->str|None:
        '描述符对上的第一方命令名。对不上则 None'
        命中=第一方命令录.按定义标识(描述符)
        if 命中 is None:
            return None
        return 命中.名


class 命令行工具:
    '斜杠命令行的切分。令牌是第一个空白之前那一段'
    @staticmethod
    def 空白下标(文本:str)->int:
        '第一个空白的下标。没有则 -1'
        序=0
        while 序<len(文本):
            if 文本[序].isspace():
                return 序
            序+=1
        return -1

    @staticmethod
    def 切令牌(文本:str)->tuple:
        '切出令牌和令牌之后的余下部分。没有空白时余下是空串'
        空=命令行工具.空白下标(文本)
        if 空==-1:
            return 文本,''
        return 文本[:空],文本[空:]

    @staticmethod
    def 会话标识(会话:object)->str:
        '触发源传来的投影是 dict，会话面是对象'
        if isinstance(会话,dict):
            return 会话['sessionId']
        return 会话.sessionId
