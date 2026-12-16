'把已发布节点收成轮次行，交给统计页签'
from .定义 import 目标名
from .汇总 import 汇总轮次

__all__=['空统计快照','统计快照构建器','统计视图定义','登记统计会话视图','统计源','统计变了']

空列表=()
空统计快照={'turns':空列表,'stepCount':0}
统计变了='conversation/session-changed'#对话绑定换快照时广播


class 统计源:
    '这一会话的 stats 目标快照。读时直接问目标'
    def __init__(自身,目标):
        '目标是 uiConversation 交回的 stats 源'
        自身.目标=目标

    def 读快照(自身):
        '没有构建器时用空统计快照'
        快照=自身.目标.取快照()
        return 空统计快照 if 快照 is None else 快照


class 统计快照构建器:
    '按键保留节点。空增量沿用上一份快照'
    def __init__(自身):
        '一开始没有节点'
        自身.节点={}
        自身.当前=空统计快照
        自身.empty=空统计快照

    def replace(自身,输入):
        '整表替换'
        自身.节点.clear()
        for 节点 in (输入 or {}).get('nodes') or []:
            自身.节点[节点['key']]=节点
        return 自身.快照()

    def apply(自身,输入):
        '没有新增就返回同一份快照'
        变更=(输入 or {}).get('upserts') or []
        if len(变更)==0:
            return 自身.当前
        for 节点 in 变更:
            自身.节点[节点['key']]=节点
        return 自身.快照()

    def 快照(自身):
        '按轮次汇总，并数出步骤'
        轮次=汇总轮次(自身.节点.values())
        步数=0
        for 回合 in 轮次:
            步数=步数+len(回合.get('steps') or [])
        自身.当前={'turns':轮次,'stepCount':步数}
        return 自身.当前


def 创建构建器():
    '每个会话目标一份。引擎按字典取 replace 和 apply'
    器=统计快照构建器()
    return {'replace':器.replace,'apply':器.apply,'empty':器.empty}


统计视图定义={'target':目标名,'create':创建构建器}


def 登记统计会话视图(上下文):
    '登记 stats 目标。卸下插件时目标一起走'
    上下文.uiConversation.views.register(统计视图定义)
