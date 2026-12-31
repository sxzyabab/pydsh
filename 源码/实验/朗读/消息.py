'按窗口从已存会话日志里读一条助手消息'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...会话.会话持久化 import 会话持久化未找到错误

lazy from dataclasses import dataclass as 数据类

__all__=['窗口事件数','回复记录','回复查找工具']
if 仅类型检查:
    from ...依赖.cordis import 上下文


@数据类(frozen=True)
class 回复记录:
    '一条助手消息的序号与 Markdown'
    序号:int
    正文:str

窗口事件数=256#每次存储调用读这么多事件


class 回复查找工具:
    '在一批会话事件里定位指定助手消息'
    @staticmethod
    def 回复在(事件表:list,消息标识:str)->回复记录|None:
        '在这一批事件里找那条助手消息'
        for 事件 in 事件表:
            if 事件['type']!='assistant/message':
                continue
            消息=事件['data']['message']
            if 消息['id']!=消息标识:
                continue
            片段=[]
            for 块 in 消息['content']:
                if 块['type']=='text':
                    片段.append(块['text'])
            return 回复记录(事件['seq'],''.join(片段))
        return None
