'压缩事务的状态，以及它在表上的合成行'
from .用量 import 上下文词数,输出词数,缓存命中率,缓存写词数,缓存读词数,是数

__all__=['压缩事件标识','新压缩状态','折叠压缩','压缩指标']


def 压缩事件标识(事件):
    '压缩事务的非空标识。事务外的事件没有'
    if not isinstance(事件,dict):
        return None
    if 事件.get('type') not in ('compaction/start','compaction/summary','compaction/end'):
        return None
    数据=事件.get('data') or {}
    值=数据.get('compactionId')
    if isinstance(值,str) and 值!='':
        return 值
    return None


def 正文字数(块列):
    '文本块的字符数，给摘要大小用'
    字数=0
    for 块 in 块列 or []:
        if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str):
            字数=字数+len(块['text'])
    return 字数


def 新压缩状态(事件):
    '一次 compaction/start 的起点'
    if 事件.get('type')!='compaction/start':
        raise RuntimeError('stats-compaction start requires compaction/start')
    数据=事件.get('data') or {}
    return {
        'compactionId':数据.get('compactionId'),
        'turn':数据.get('turn'),
        'startSeq':事件.get('seq'),
        'startTime':事件.get('time'),
        'summarySeq':None,
        'endSeq':None,
        'endTime':None,
        'error':None,
        'provider':None,
        'model':None,
        'usage':None,
        'shadowedTokens':None,
        'summaryChars':None,
        'checkpointSeq':None,
    }


def 折叠压缩(状态,事件):
    '把摘要或结束折进已打开的压缩状态'
    种类=事件.get('type')
    数据=事件.get('data') or {}
    if 种类=='compaction/summary':
        下=dict(状态)
        下['summarySeq']=事件.get('seq')
        下['provider']=数据.get('provider')
        下['model']=数据.get('model')
        下['usage']=数据.get('usage')
        下['shadowedTokens']=数据.get('shadowedTokenCount')
        下['summaryChars']=正文字数(数据.get('summary'))
        return 下
    if 种类=='compaction/end':
        下=dict(状态)
        if 状态.get('turn') is None:
            下['turn']=数据.get('turn')
        下['endSeq']=事件.get('seq')
        下['endTime']=事件.get('time')
        下['error']=数据.get('error')
        return 下
    return 状态


def 压缩指标(状态):
    '一行压缩的展示值。量不到的留空'
    用量=状态.get('usage')
    结束=状态.get('endTime')
    开始=状态.get('startTime')
    return {
        'compactionId':状态.get('compactionId'),
        'turn':状态.get('turn'),
        'startTime':开始,
        'endTime':结束,
        'wall':max(0,结束-开始) if 是数(结束) and 是数(开始) else None,
        'running':状态.get('endSeq') is None,
        'context':上下文词数(用量),
        'output':输出词数(用量),
        'cacheHit':缓存命中率(用量),
        'cacheRead':缓存读词数(用量),
        'cacheWrite':缓存写词数(用量),
        'provider':状态.get('provider'),
        'model':状态.get('model'),
        'shadowedTokens':状态.get('shadowedTokens'),
        'summaryChars':状态.get('summaryChars'),
        'error':状态.get('error'),
    }
