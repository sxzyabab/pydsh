'''审批详情里的关联命令。节点来自线协议，只在这里收窄成字符串'''
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span,text
lazy from ....ui_基础界面组件 import 组件

__all__=['审批命令','命令自调用读取','审批规格','审批规格读取']


@数据类(frozen=True)
class 审批规格:
    '无聊天目标则无命令。只认 start 且 callId 相同的根调用。'
    命令:object=None


class 命令自调用读取:
    '关联工具调用的命令参数'
    @staticmethod
    def 命令自调用(调用:object)->str|None:
        '从关联工具调用的参数里取出 command。解析失败就没有'
        if type(调用) is not dict:
            return None
        原文=调用['argsRaw'] if 'argsRaw' in 调用 else None
        if type(原文) is not str:
            return None
        try:
            参数=json.loads(原文)
        except json.JSONDecodeError:
            return None
        if type(参数) is not dict:
            return None
        if 'command' not in 参数:
            return None
        命令=参数['command']
        if type(命令) is str:
            return 命令
        return None


class 审批规格读取:
    '审批详情份额的归一'
    @staticmethod
    def 读审批规格(属性:dict)->审批规格:
        '份额只在这里读一次，渲染只读字段'
        聊天目标=属性['聊天目标'] if '聊天目标' in 属性 else None
        if 聊天目标 is None:
            return 审批规格()
        调用号=属性['callId'] if 'callId' in 属性 else None

        def 挑选(快照:object)->str|None:
            '遍历节点，只认还在 start 的根调用'
            节点表=快照['nodes'] if type(快照) is dict and 'nodes' in 快照 else None
            if type(节点表) is not dict:
                return None
            for 节点 in 节点表.values():
                if type(节点) is not dict:
                    continue
                if 'kind' not in 节点 or 节点['kind']!='tool-call':
                    continue
                数据=节点['data'] if 'data' in 节点 and type(节点['data']) is dict else {}
                根调用=数据['root'] if 'root' in 数据 else None
                if type(根调用) is not dict:
                    continue
                根号=根调用['callId'] if 'callId' in 根调用 else None
                if 根号!=调用号:
                    continue
                if 'kind' in 根调用:
                    continue
                相位=根调用['phase'] if 'phase' in 根调用 else None
                if 相位!='start':
                    continue
                return 命令自调用读取.命令自调用(根调用)
            return None

        命令=挑选(聊天目标.取快照())
        if type(命令) is str:
            return 审批规格(命令=命令)
        return 审批规格()


class 审批命令(组件):
    '审批详情里显示关联工具调用的命令文本'
    __样式表__=()

    def 渲染(自身)->object:
        '只有命令文字，没有命令就不画'
        命令=审批规格读取.读审批规格(自身.属性).命令
        if 命令 is None:
            return span({})
        return span({},text(命令))
