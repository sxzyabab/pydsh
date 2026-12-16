'整段会话合计。宿主 projection 还在时不随客户端分页丢掉'
from dataclasses import dataclass as 数据类

__all__=['会话合计','合计字典','投影合计']

@数据类(frozen=True)
class 会话合计:
    '页脚一行的固定字段。交给度量格时再用合计字典按原键组回去'
    turnCount:object
    stepCount:object
    context:object
    output:object
    cacheHit:object
    cacheRead:object
    cacheWrite:object
    cacheContext:object
    ttft:object
    ttftPending:object
    model:object
    modelPending:object
    tps:object
    tool:object
    toolPending:object
    toolWall:object
    wall:object

def 合计字典(合计):
    '度量格同时吃轮次行，这里按原键交回去'
    return {
        'turnCount':合计.turnCount,
        'stepCount':合计.stepCount,
        'context':合计.context,
        'output':合计.output,
        'cacheHit':合计.cacheHit,
        'cacheRead':合计.cacheRead,
        'cacheWrite':合计.cacheWrite,
        'cacheContext':合计.cacheContext,
        'ttft':合计.ttft,
        'ttftPending':合计.ttftPending,
        'model':合计.model,
        'modelPending':合计.modelPending,
        'tps':合计.tps,
        'tool':合计.tool,
        'toolPending':合计.toolPending,
        'toolWall':合计.toolWall,
        'wall':合计.wall,
    }

def 读取字段(对象,字段名):
    '字典或对象上的字段'
    if isinstance(对象,dict):
        return 对象[字段名]
    return getattr(对象,字段名)


def 投影合计(统计,用量):
    '整段会话的轮次、步、墙钟和词数。缺任一份投影就没有全量合计'
    if 统计 is None or 用量 is None:
        return None
    上下文=读取字段(用量,'uncachedInputTokens')+读取字段(用量,'cacheReadTokens')+读取字段(用量,'cacheWriteTokens')
    步数=读取字段(统计,'steps')
    活跃=None if 步数==0 else 读取字段(统计,'llmMs')+读取字段(统计,'toolMs')
    解码毫秒=读取字段(统计,'decodeMs')
    return 会话合计(
        读取字段(统计,'turns'),步数,
        None if 步数==0 else 上下文,
        None if 步数==0 else 读取字段(用量,'outputTokens'),
        min(1,读取字段(用量,'cacheReadTokens')/上下文) if 上下文>0 else None,
        None if 步数==0 else 读取字段(用量,'cacheReadTokens'),
        None if 步数==0 else 读取字段(用量,'cacheWriteTokens'),
        None if 步数==0 else 上下文,
        None if 读取字段(统计,'ttftSteps')==0 else 读取字段(统计,'ttftMs'),
        0,
        None if 步数==0 else 读取字段(统计,'llmMs'),
        0,
        None if 步数<=0 or 解码毫秒<=0 else 读取字段(统计,'decodeTokens')/(解码毫秒/1000),
        None if 步数==0 else 读取字段(统计,'toolMs'),
        0,
        None if 步数==0 else 读取字段(统计,'toolMs'),
        活跃,
    )
