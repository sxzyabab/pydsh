'主列是对话时，把主视图那份会话的标题写进页面标题。不建节点'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
if 仅类型检查:
    from ...内核.会话 import 会话存储

__all__=['文档标题','文档标题工具']

产品名变量='DSH_CLIENT_TITLE'#发行时定的产品名
本地构建名='DSH 本地构建'#没有发行名时的退路


class 文档标题工具:
    '页面标题用的产品名'

    @staticmethod
    def 产品名()->str:
        '发行时定的产品名。没有就用本地构建名'
        名字=os.environ.get(产品名变量)
        if 名字 is None or 名字=='':
            return 本地构建名
        return 名字


class 文档标题:
    '主列是对话时把那份会话的标题写进页面标题，其余时候只写产品名'
    def __init__(自身,页面能力:object,会话面:会话存储):
        '记下窄门面与会话列表适配层。读发生在 写入'
        自身.能力=页面能力
        自身.会话面=会话面
        自身.已写=None
        自身.已拆=False

    def 取在屏标题(自身)->object|None:
        'retainedBy.mainView 大于 0 的第一份会话的标题'
        状态=自身.会话面.list.取快照()
        按标识=状态['byId']
        for 会话 in 按标识.values():
            主视图=会话['retainedBy'].get('mainView')
            if 主视图 is not None and 主视图>0:
                return 会话.get('title')
        return None

    def 写入(自身,主列是对话:bool):
        '算出这一轮的页面标题。和上次不同才写'
        if 自身.已拆:
            return
        标题=自身.取在屏标题() if 主列是对话 else None
        名字=文档标题工具.产品名()
        if 标题 is None:
            文本=名字
        else:
            文本=str(标题)+' — '+str(名字)
        if 文本==自身.已写:
            return
        自身.已写=文本
        自身.能力.页面标题(文本)

    def 拆除(自身):
        '把页面标题收回产品名'
        if 自身.已拆:
            return
        自身.已拆=True
        if 自身.已写 is not None:
            自身.能力.页面标题(文档标题工具.产品名())
        自身.已写=None
