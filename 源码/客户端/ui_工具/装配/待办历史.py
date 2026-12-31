'待办历史的登记。写入索引与调用前驱目标都装在这里'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 工具界面错误
lazy from ..模型.待办差异 import 待办工具名
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['待办历史登记','待办历史工具','待办历史目标']

写入事件='todo/write'
调用事件='tool/call'
派发事件='tool/ptc-dispatch-start'
待办历史目标='tool-todo-history'
写入种类='tool-todo-write'
调用种类='tool-todo-call'
无发布标记='none'


class 待办历史登记:
    '''把已记录的待办写入与调用前驱目标装进会话视图。

    事件定义与视图定义是 cordis 的协议槽，键名保持框架原文。'''

    @staticmethod
    def 匹配写入(事件:dict)->dict|None:
        'todo/write 起步'
        if 事件.get('type')==写入事件:
            return {'id':str(事件['seq']),'role':'start'}
        return None

    @staticmethod
    def 起步写入(_上下文:object,匹配:dict)->list:
        '取出写入列表'
        if 匹配['event']['type']!=写入事件:
            raise 工具界面错误('待办写入索引只收 '+写入事件)
        return 匹配['event']['data']['todos']

    @staticmethod
    def 保持状态(上下文:dict)->object:
        '状态不变'
        return 上下文['state']

    @staticmethod
    def 无发布(_上下文:object)->str:
        '不发布视图节点'
        return 无发布标记

    @staticmethod
    def 匹配调用(事件:dict)->dict|None:
        '根或嵌套 todo_write 起步'
        if 事件.get('type')==调用事件:
            数据=事件.get('data')
            if type(数据) is dict and 数据.get('name')==待办工具名:
                return {'id':str(数据['callId']),'role':'start'}
        if 事件.get('type')==派发事件:
            数据=事件.get('data')
            if type(数据) is dict and 数据.get('name')==待办工具名:
                return {'id':str(数据['subCallId']),'role':'start'}
        return None

    @staticmethod
    def 起步调用(_上下文:object,_匹配:object,读取:object)->dict:
        '前一次写入留下的清单。视图节点是记录，直接读它的 state'
        先前=读取.previous(写入种类)
        if 先前 is None:
            return {'todos':None}
        return {'todos':先前['state']}

    @staticmethod
    def 构建调用节点(上下文:dict)->dict|None:
        '状态缺席则不建节点'
        if 上下文.get('state') is None:
            return None
        return {
            'key':上下文['key'],
            'kind':上下文['kind'],
            'id':上下文['id'],
            'target':待办历史目标,
            'data':上下文['state'],
        }

    @staticmethod
    def 创建历史()->dict:
        '增量查找快照。后续写入保留更早基线'
        调用表={}

        def 整表替换(载荷:dict)->dict:
            '整表换掉'
            nonlocal 调用表
            调用表={}
            for 节点 in 载荷['nodes']:
                调用表[节点['id']]=节点['data']
            return 调用表

        def 应用更新(载荷:dict)->dict:
            '有更新才复制一份再改'
            nonlocal 调用表
            更新=载荷['upserts']
            if len(更新)>0:
                调用表=dict(调用表)
                for 节点 in 更新:
                    调用表[节点['id']]=节点['data']
            return 调用表
        return {'empty':调用表,'replace':整表替换,'apply':应用更新}

    @classmethod
    def 写入定义(类)->dict:
        '已记录待办写入的索引定义'
        return {
            'kind':写入种类,
            'match':类.匹配写入,
            'start':类.起步写入,
            'update':类.保持状态,
            'publication':类.无发布,
        }

    @classmethod
    def 调用定义(类)->dict:
        '调用前驱目标与视图节点的定义'
        return {
            'kind':调用种类,
            'target':待办历史目标,
            'match':类.匹配调用,
            'start':类.起步调用,
            'update':类.保持状态,
            'buildViewNode':类.构建调用节点,
        }

    @classmethod
    def 视图定义(类)->dict:
        '待办历史视图的登记项'
        return {'target':待办历史目标,'create':类.创建历史}


class 待办历史工具:
    '待办历史索引与调用前驱目标的安装'

    @staticmethod
    def 登记待办历史(上下文:上下文):
        '安装已记录写入索引与调用前驱目标'
        上下文.uiConversation.events.register(待办历史登记.写入定义())
        上下文.uiConversation.events.register(待办历史登记.调用定义())
        上下文.uiConversation.views.register(待办历史登记.视图定义())
