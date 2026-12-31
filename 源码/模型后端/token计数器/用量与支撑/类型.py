'回放 token 计量的值类型：测量基线、步坐标、用量锚点、回放折叠与测量结果'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '测量基线无','测量基线估算','测量基线用量',
    '步坐标','用量锚点','回放折叠','令牌测量',
]


@数据类(frozen=True)
class 测量基线无:
    '还没有可锚定的请求。令牌恒为零，字段存在只为让三种基线同形'
    令牌:int=0
    种类='none'

    def 成字典(自身)->dict:
        '交出测量时按原键组回'
        return {'kind':自身.种类,'tokens':0}


@数据类(frozen=True)
class 测量基线估算:
    '整封请求的固定启发式'
    令牌:int
    种类='estimated'

    def 成字典(自身)->dict:
        '交出测量时按原键组回'
        return {'kind':自身.种类,'tokens':自身.令牌}


@数据类(frozen=True)
class 测量基线用量:
    '最近一次成功调用的提供方用量。计数按键值对存成不可变序列，因此可哈希'
    令牌:int
    用量:tuple
    种类='usage'

    @classmethod
    def 从用量(类,令牌:int,用量:dict)->测量基线用量:
        '把提供方用量拆离成键值对，事件字典此后被改写也不影响这一份'
        return 类(令牌,tuple(用量.items()))

    def 成字典(自身)->dict:
        '交出测量时按原键组回，usage 只在种类为用量时出现'
        return {'kind':自身.种类,'tokens':自身.令牌,'usage':dict(自身.用量)}


@数据类(frozen=True)
class 步坐标:
    '一个打开中的回合与步'
    回合:object
    步骤:object


@数据类(frozen=True)
class 用量锚点:
    '最近一次可复用的信封、表面合计与基线'
    请求头:object
    表面令牌:int
    基线:测量基线无|测量基线估算|测量基线用量


@数据类(frozen=True)
class 回放折叠:
    '一份会话已追上的计量折叠。表面是按位置的节点表，只随折叠整体替换'
    已消费:int
    请求头:object
    表面:tuple
    表面令牌:int
    步起点:步坐标|None
    锚点:用量锚点|None


@数据类(frozen=True)
class 令牌测量:
    '某一已消费日志修订处拆出来的请求压力与表面。日志修订等于下一条未读序号'
    日志修订:int
    基线:测量基线无|测量基线估算|测量基线用量
    表面增量令牌:int
    合计令牌:int
    表面令牌:int
    节点:tuple

    def 成字典(自身)->dict:
        '交出测量时的完整原键树。基线已拆离，节点在这里重新生成'
        节点表=[]
        for 节点 in 自身.节点:
            节点表.append({
                'seq':节点.序号,
                'tokens':节点.令牌,
                'heuristicTokens':节点.启发式令牌,
            })
        return {
            'logRevision':自身.日志修订,
            'baseline':自身.基线.成字典(),
            'surfaceDeltaTokens':自身.表面增量令牌,
            'totalTokens':自身.合计令牌,
            'surfaceTokens':自身.表面令牌,
            'nodes':节点表,
        }
