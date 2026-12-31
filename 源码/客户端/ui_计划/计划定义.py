'submitted-plan 这类会话节点的定义。键名是上游生命周期契约，跨线保留原文'
from __future__ import annotations
lazy from .计划 import 已提交计划

__all__=['计划定义','计划定义工具']


class 计划定义工具:
    'submitted-plan 节点的匹配、起始、更新与视图节点构造。定义体只收 dict 上下文'

    @staticmethod
    def 匹配(事件:dict)->dict|None:
        '命中 exit_plan_mode。PTC 结算是更新，其余是起始'
        计划=已提交计划.从事件(事件)
        if 计划 is None:
            return None
        角色='update' if 事件['type']=='tool/ptc-dispatch' else 'start'
        return {'id':计划.调用标识,'role':角色}

    @staticmethod
    def 起始(上下文:dict,匹配项:dict,读者:object=None)->已提交计划|None:
        '起始态就是这条匹配里的已提交计划。组装器会多传读者，这份定义不读历史'
        return 已提交计划.从事件(匹配项['event'])

    @staticmethod
    def 更新(上下文:dict,匹配项:object=None)->object:
        '后来的结算留在原来的卡片上，不改内容'
        return 上下文['state']

    @staticmethod
    def 构建视图节点(上下文:dict)->dict|None:
        '建成隐藏的聊天节点，卡片改由回合尾去读'
        起始项=上下文['start']
        if 起始项 is None and len(上下文['matches'])>0:
            起始项=上下文['matches'][0]
        数据=上下文['state']
        if 数据 is None and 起始项 is not None:
            数据=已提交计划.从事件(起始项['event'])
        if 数据 is None or 起始项 is None:
            return None
        return {
            'key':上下文['key'],
            'kind':'submitted-plan',
            'id':上下文['id'],
            'target':'chat',
            'anchorSeq':起始项['event']['seq'],
            'location':起始项['location'],
            'visibility':'hidden',
            'data':数据.转字典(),
        }

计划定义={
    'kind':'submitted-plan',
    'target':'chat',
    'match':计划定义工具.匹配,
    'start':计划定义工具.起始,
    'update':计划定义工具.更新,
    'buildViewNode':计划定义工具.构建视图节点,
}
