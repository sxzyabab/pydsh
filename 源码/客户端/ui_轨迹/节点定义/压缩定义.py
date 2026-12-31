'轨迹压缩定义：压缩请求与会话结束'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 轨迹错误
lazy from ..支撑.轨迹节点 import 压缩状态,压缩贡献,会话结束贡献,轨迹信封
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['压缩定义']


class 压缩定义:
    '轨迹压缩请求与会话边界的生命周期'
    @staticmethod
    def 检查点标识(事件:dict)->str|None:
        '用户消息里的压缩检查点'
        if 事件.get('type')!='user/message':
            return None
        来源=(事件.get('data') or {}).get('source')
        if not isinstance(来源,dict):
            return None
        if 来源.get('kind')=='compact-checkpoint' and isinstance(来源.get('compactionId'),str) and 来源['compactionId']!='':
            return 来源['compactionId']
        return None

    @staticmethod
    def 匹配(事件:dict)->dict|None:
        '压缩开始、摘要、结束，以及对应检查点'
        类型=事件.get('type')
        if 类型 in ('compaction/start','compaction/summary','compaction/end'):
            值=(事件.get('data') or {}).get('compactionId')
            if isinstance(值,str) and 值!='':
                return {'id':值,'role':'start' if 类型=='compaction/start' else 'update'}
        检查点=压缩定义.检查点标识(事件)
        if 检查点 is None:
            return None
        return {'id':检查点,'role':'update'}

    @staticmethod
    def 开始(_上下文:dict,匹配:dict,_读取器:object=None)->压缩状态:
        '必须从 compaction/start 开'
        if 匹配['event'].get('type')!='compaction/start':
            raise 轨迹错误('轨迹压缩只能由 compaction/start 触发')
        return 压缩状态(开始=匹配)

    @staticmethod
    def 更新(上下文:dict,匹配:dict)->压缩状态:
        '摘要、结束或检查点写进同一条状态'
        类型=匹配['event'].get('type')
        状态=上下文.get('state')
        if 状态 is None:
            状态=压缩状态()
        if 类型=='compaction/summary':
            return 压缩状态(开始=状态.开始,摘要=匹配,结束=状态.结束,检查点=状态.检查点)
        if 类型=='compaction/end':
            return 压缩状态(开始=状态.开始,摘要=状态.摘要,结束=匹配,检查点=状态.检查点)
        if 压缩定义.检查点标识(匹配['event']) is None:
            return 状态
        return 压缩状态(开始=状态.开始,摘要=状态.摘要,结束=状态.结束,检查点=匹配)

    @staticmethod
    def 视图(上下文:dict)->dict|None:
        '收成一条压缩请求'
        状态=上下文.get('state')
        if 状态 is None:
            return None
        请求=状态.请求()
        if 请求 is None:
            return None
        return 轨迹信封.构造(上下文,请求.起始序号,压缩贡献(请求=请求))

    @staticmethod
    def 会话结束匹配(事件:dict)->dict|None:
        '会话结束种子各开一条'
        if 事件.get('type')=='session/end-seed':
            return {'id':str(事件.get('seq')),'role':'start'}
        return None

    @staticmethod
    def 会话结束开始(_上下文:dict,匹配:dict,_读取器:object=None)->会话结束贡献:
        '记下序号和时间'
        return 会话结束贡献(序号=匹配['event'].get('seq'),时刻=匹配['event'].get('time'))

    @staticmethod
    def 会话结束更新(上下文:dict,_匹配:object=None)->object:
        '更新不改状态'
        return 上下文.get('state')

    @staticmethod
    def 会话结束视图(上下文:dict)->dict|None:
        '有状态才贡献会话结束'
        状态=上下文.get('state')
        if 状态 is None:
            return None
        return 轨迹信封.构造(上下文,状态.序号,状态)

    @staticmethod
    def 登记(上下文:上下文):
        '登记轨迹压缩请求和会话边界'
        上下文.uiConversation.events.register({
            'kind':'trajectory-compaction',
            'target':'trajectory',
            'match':压缩定义.匹配,
            'start':压缩定义.开始,
            'update':压缩定义.更新,
            'buildViewNode':压缩定义.视图,
        })
        上下文.uiConversation.events.register({
            'kind':'trajectory-session-end',
            'target':'trajectory',
            'match':压缩定义.会话结束匹配,
            'start':压缩定义.会话结束开始,
            'update':压缩定义.会话结束更新,
            'buildViewNode':压缩定义.会话结束视图,
        })
