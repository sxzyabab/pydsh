'整段会话合计。宿主 projection 还在时不随客户端分页丢掉'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['会话合计','统计投影视图','用量投影视图','统计度量','投影合计']

@数据类(frozen=True)
class 会话合计:
    '页脚一行的固定字段。交给度量格时用成度量'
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

    def 成度量(自身)->统计度量:
        '页脚合计交给度量格和时间条'
        return 统计度量(
            False,None,自身.wall,自身.ttft,自身.model,自身.tool,自身.toolWall,
            自身.ttftPending,自身.modelPending,自身.toolPending,
            自身.context,自身.output,自身.cacheHit,自身.cacheRead,自身.cacheWrite,自身.cacheContext,
            自身.tps,0,False,False,
        )

@数据类(frozen=True)
class 统计度量:
    '度量格、时间条和状态共用的一行数值'
    进行中: bool
    开始时刻: object
    墙钟: object
    首词毫秒: object
    模型毫秒: object
    工具毫秒: object
    工具墙钟: object
    首词未完: object
    模型未完: object
    工具未完: object
    上下文: object
    输出: object
    缓存命中: object
    缓存读: object
    缓存写: object
    缓存上下文: object
    每秒词数: object
    重试: object
    中断: bool
    中止: bool

@数据类(frozen=True)
class 统计投影视图:
    'sessionStats 投影视图。字典只在投影边界进出'
    轮次:object
    步数:object
    模型毫秒:object
    工具毫秒:object
    首令牌毫秒:object
    首令牌步数:object
    解码毫秒:object
    解码令牌:object

    @staticmethod
    def 从原始(值:dict)->统计投影视图:
        '投影交来的 totals 字典收成对象'
        return 统计投影视图(
            值['turns'],值['steps'],值['llmMs'],值['toolMs'],
            值['ttftMs'],值['ttftSteps'],值['decodeMs'],值['decodeTokens'],
        )

@数据类(frozen=True)
class 用量投影视图:
    'tokenUsage 投影视图。字典只在投影边界进出'
    未缓存输入:object
    输出:object
    缓存读:object
    缓存写:object

    @staticmethod
    def 从原始(值:dict)->用量投影视图:
        '投影交来的四桶字典收成对象'
        return 用量投影视图(
            值['uncachedInputTokens'],值['outputTokens'],
            值['cacheReadTokens'],值['cacheWriteTokens'],
        )

def 投影合计(统计:object,用量:object)->会话合计|None:
    '整段会话的轮次、步、墙钟和词数。缺任一份投影就没有全量合计'
    if 统计 is None or 用量 is None:
        return None
    统计视图=统计投影视图.从原始(统计)
    用量视图=用量投影视图.从原始(用量)
    上下文=用量视图.未缓存输入+用量视图.缓存读+用量视图.缓存写
    步数=统计视图.步数
    活跃=None if 步数==0 else 统计视图.模型毫秒+统计视图.工具毫秒
    解码毫秒=统计视图.解码毫秒
    return 会话合计(
        统计视图.轮次,步数,
        None if 步数==0 else 上下文,
        None if 步数==0 else 用量视图.输出,
        min(1,用量视图.缓存读/上下文) if 上下文>0 else None,
        None if 步数==0 else 用量视图.缓存读,
        None if 步数==0 else 用量视图.缓存写,
        None if 步数==0 else 上下文,
        None if 统计视图.首令牌步数==0 else 统计视图.首令牌毫秒,
        0,
        None if 步数==0 else 统计视图.模型毫秒,
        0,
        None if 步数<=0 or 解码毫秒<=0 else 统计视图.解码令牌/(解码毫秒/1000),
        None if 步数==0 else 统计视图.工具毫秒,
        0,
        None if 步数==0 else 统计视图.工具毫秒,
        活跃,
    )
