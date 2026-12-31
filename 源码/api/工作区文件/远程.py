'本树 workspaceFiles：用 sessions 拼作用域，再直接 stat'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 远程错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '工作区文件远程工具',
]


class 工作区文件远程工具:
    '用会话拼作用域，再直接 stat'
    @staticmethod
    def 解析工作区文件作用域(上下文:上下文,会话标识:str)->dict|None:
        '用 sessions 的头，或 sessionPersistence 的冷头，拼出 stat 要的作用域'
        会话库=上下文.获取服务('sessions')
        存活=会话库.获取(会话标识)
        头=存活.header if 存活 is not None else None
        if 头 is None:
            持久化=上下文.获取服务('sessionPersistence',False)#缺服务时不抛
            快照=None if 持久化 is None else 持久化.观察(会话标识)
            头=None if 快照 is None else 快照['header']
        if 头 is None:
            return None
        if 'cwd' in 头 and 头['cwd'] is not None:
            根=头['cwd']
        else:
            根=上下文.获取服务('sandboxPolicy').工作区根#部署回落根
        return {'sessionId':会话标识,'workspaceRoot':根}

    @staticmethod
    def 读取文件状态(上下文:上下文,会话标识:str,路径:str,信号:object)->dict:
        '直接 stat。失败收成 ok 为假的帧'
        作用域=工作区文件远程工具.解析工作区文件作用域(上下文,会话标识)
        if 作用域 is None:
            return {'ok':False,'error':远程错误(
                'workspace-file/unknown-workspace',
                f'会话 "{会话标识}" 没有工作区文件范围',
                {'sessionId':会话标识},
            )}
        try:
            值=上下文.获取服务('workspaceFiles').读取状态(作用域,路径,None)
        except BaseException as 错误:
            if isinstance(错误,远程错误):
                return {'ok':False,'error':错误}
            raise#其它原样
        return {'ok':True,'value':值}
