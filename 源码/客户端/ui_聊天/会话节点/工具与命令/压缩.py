from __future__ import annotations
lazy from .命令 import 压缩检查点
lazy from ..节点工厂 import 聊天节点工具

__all__=['压缩定义']


class 自动压缩会话节点:
    '自动压缩在会话节点生命周期上的钩子'
    @staticmethod
    def 压缩匹配(事件:dict)->dict|None:
        '自动压缩。已经挂在命令上的检查点不认'
        检查点=压缩检查点.压缩来源(事件)
        if isinstance(检查点,dict) and 检查点.get('sourceCommandId') is None:
            return {'id':检查点['compactionId'],'role':'update'}
        if 事件.get('type') in ('compaction/start','compaction/summary','compaction/end'):
            数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
            if 数据.get('sourceCommandId') is not None:
                return None
            标识=数据.get('compactionId')
            if not isinstance(标识,str) or 标识=='':
                return None
            return {'id':标识,'role':'start' if 事件.get('type')=='compaction/start' else 'update'}
        return None

    @staticmethod
    def 压缩开始(上下文:object=None,匹配项:object=None)->dict:
        '自动压缩从空状态开始'
        return {}

    @staticmethod
    def 压缩更新(上下文:object,匹配项:object)->dict:
        '后续摘要和检查点并进同一状态'
        状态=上下文.get('state') if isinstance(上下文,dict) else {}
        return 压缩检查点.更新压缩状态(状态 if isinstance(状态,dict) else {},匹配项)

    @staticmethod
    def 压缩回退(上下文:dict)->dict:
        '没有状态时从已加载匹配里找摘要和检查点'
        匹配=上下文.get('matches') if isinstance(上下文.get('matches'),list) else []
        摘要=None
        检查点=None
        for 项 in 匹配:
            事件=项.get('event') if isinstance(项,dict) else None
            if not isinstance(事件,dict):
                continue
            if 摘要 is None and 事件.get('type')=='compaction/summary':
                摘要=项
            if 检查点 is None and 压缩检查点.压缩来源(事件) is not None:
                检查点=项
        状态={}
        if 摘要 is not None:
            状态['summary']=摘要
        if 检查点 is not None:
            状态['checkpoint']=检查点
        return 状态

    @staticmethod
    def 压缩建视图(上下文:dict)->dict|None:
        '检查点落地才画出压缩标记'
        状态=上下文.get('state')
        if not isinstance(状态,dict):
            状态=自动压缩会话节点.压缩回退(上下文)
        if 状态.get('checkpoint') is None:
            return None
        标记=压缩检查点.压缩摘要(状态.get('summary'),状态['checkpoint'])
        return 聊天节点工具.构造(上下文,'compaction',标记.get('seq'),标记)

压缩定义={
    'kind':'compaction',
    'target':'chat',
    'match':自动压缩会话节点.压缩匹配,
    'start':自动压缩会话节点.压缩开始,
    'update':自动压缩会话节点.压缩更新,
    'buildViewNode':自动压缩会话节点.压缩建视图,
}
