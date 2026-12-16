'面向人类的 /compact 命令，经压缩服务接口触发手动压缩'
from ...交互.命令 import 命令定义标识
from ..压缩 import (
    手动压缩错误,
    压缩正忙,
    压缩历史已变,
    压缩摘要失败,
    压缩提交失败,
    压缩未能保存,
)

用法='用法：/compact（无参数）'

__all__=['用法','预期失败','执行压缩','命令_压缩插件']

def 预期失败(错误):
    '把预期的能力失败转成简短的仅人类结果'
    if isinstance(错误,压缩正忙):
        return {'kind':'error','text':'压缩不可用，因为本进程已有进行中的压缩，或智能体并非空闲。'}
    if isinstance(错误,压缩历史已变):
        return {'kind':'error','text':'选定要压缩的历史在替换前已变化。对话未改动；本次尝试已记入会话日志。'}
    if isinstance(错误,压缩摘要失败):
        return {'kind':'error','text':'压缩未能产出有用的摘要。对话未改动；本次尝试已记入会话日志。'}
    if isinstance(错误,压缩提交失败):
        return {'kind':'error','text':'压缩未能干净结束；部分会话历史可能已变化。重试前请检查当前会话状态。'}
    if isinstance(错误,压缩未能保存):
        return {'kind':'error','text':'压缩已完成，但会话未能保存。'}
    raise TypeError('不认识的手动压缩失败：'+type(错误).__name__)

def 执行压缩(上下文,调用):
    """执行一次无参数的手动压缩请求。
    调用是 dict。返回命令结局"""
    原文=调用['rawInput'] if 'rawInput' in 调用 else ''
    if len(str(原文).strip())>0:
        return {'kind':'error','text':用法}
    配对=调用['commandId'] if 'commandId' in 调用 else None
    try:
        结果=上下文.compaction.立即压缩(调用['agent'],配对)
    except BaseException as 错误:
        if isinstance(错误,手动压缩错误):
            return 预期失败(错误)
        raise#其余失败交给命令注册表
    if 结果 is None:
        return {'kind':'success','text':'尚无可压缩的历史。'}
    return {
        'kind':'success',
        'text':'已压缩 '+str(len(结果['shadowedSeqs']))+' 条历史（约 '+str(结果['shadowedTokenCount'])+' tokens）。',
        'sourceEventSeq':结果['summarySeq'],
    }

class 命令_压缩插件:
    '为每个已组合的人类命令适配器注册 /compact'
    依赖=['commands','compaction']#命令注册表与压缩缝

    def __init__(自身,上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        def 处理(调用):
            '处理一条 /compact，返回命令结局'
            return 执行压缩(上下文,调用)
        上下文.commands.登记({
            'definitionId':命令定义标识('@deepseek-ai/dsh-command-compact'),
            'name':'compact',
            'description':'压缩较早的对话历史',
            'handler':处理,
        })

default=命令_压缩插件
