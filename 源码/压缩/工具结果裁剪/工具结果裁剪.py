'可安全重放、无模型的工具结果修剪服务'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from ...依赖.schemastery import 数字字段
from ...模型后端.llm import 消息工具
from .异常 import 工具结果裁剪错误
from .配置 import 默认预算,修剪标记,修剪预算
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话

__all__=[#仅中文公开名；Cordis 槽英文别名不入表
    '默认预算','修剪标记','修剪预算','工具结果修剪器','工具结果裁剪错误',
]

配置={#插件配置模式
    'thresholdChars':数字字段(默认值=默认预算.阈值),
    'headChars':数字字段(默认值=默认预算.开头),
    'tailChars':数字字段(默认值=默认预算.结尾),
}

@数据类(frozen=True)
class 修剪结果:
    '一次修剪的产物，附带修剪前后的码点数，调用方不必再测'
    内容块:tuple
    修剪前:int
    修剪后:int

@数据类(frozen=True)
class 修剪条目:
    '一条已落地表面替换的记账，离开本包时再组回服务契约的驼峰键'
    原序号:int
    替换序号:int
    调用标识:str|None
    修剪前码点:int
    修剪后码点:int

    def 转字典(自身)->dict:
        '按服务契约的键名写出记账字典'
        return {
            'originalSeq':自身.原序号,
            'replacementSeq':自身.替换序号,
            'callId':自身.调用标识,
            'charsBefore':自身.修剪前码点,
            'charsAfter':自身.修剪后码点,
        }

@数据类(frozen=True)
class 修剪会话结果:
    '一次会话修剪的记账与去掉的码点数'
    条目:tuple
    去掉码点:int

class 工具结果修剪器(服务):
    '确定性修剪超预算工具结果。影子价要 token-meter'
    依赖=['tokenMeter']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '以 toolResultPruner 名安装，并解析冻结的字符预算'
        if 配置值 is None:
            配置值={}
        super().__init__(上下文,'toolResultPruner')
        自身.配置=修剪预算.从配置(配置值)

    def 测量码点数(自身,块列表:list)->int:
        '按 Unicode 码点测量文本内容；非文本块代价为零'
        return sum(len(块['text']) for 块 in 块列表 if 块['type']=='text' and 'text' in 块)

    def 修剪内容(自身,块列表:list)->修剪结果|None:
        '''替换超预算的文本中间，同时保留富块顺序。

        文本切片按 Unicode 码点而非 UTF-16 码元，因此保留边界不会拆开代理对。
        字素簇仍可能被切开。未超阈值返回 None。
        修剪前后的码点数随结果一起交出，调用方不必重新测量
        '''
        预算=自身.配置
        总码点=自身.测量码点数(块列表)
        if 总码点<=预算.阈值:
            return None
        删除起点=预算.开头
        删除终点=总码点-预算.结尾
        修剪块=[]
        已消费=0#原文本里已经走过的码点数
        已插标记=False
        for 块 in 块列表:
            if 块['type']!='text' or 'text' not in 块:#非文本原样保留
                修剪块.append(块)
                continue
            原文=块['text']
            块起点=已消费
            块终点=块起点+len(原文)
            头结束=min(len(原文),max(0,删除起点-块起点))
            尾开始=min(len(原文),max(0,删除终点-块起点))
            #只有与删除区间相交的文本块才插标记，整段落进删除区间的块会被整个丢掉
            相交删除=块起点<删除终点 and 块终点>删除起点
            标记='' if 已插标记 or not 相交删除 else 修剪标记
            if len(标记)>0:
                已插标记=True
            文本=原文[0:头结束]+标记+原文[尾开始:]
            if len(文本)>0:
                修剪块.append(dict(块,text=文本))
            已消费=块终点
        if not 已插标记:#没找到被删跨度说明区间算错了
            raise 工具结果裁剪错误('tool-result prune: 找不到被移除的文本片段')
        之后码点=自身.测量码点数(修剪块)
        #不变量：解析配置已保证 开头+标记+结尾 不超过阈值，修剪后必然更小。
        #这里保留断言，是为了在配置校验被绕过时大声失败，而不是静默写回更大的内容
        if 之后码点>预算.阈值 or 之后码点>=总码点:
            raise 工具结果裁剪错误('tool-result prune: 替换文本必须更小且落在阈值内')
        return 修剪结果(tuple(修剪块),总码点,之后码点)

    def 修剪会话(自身,会话:会话)->修剪会话结果:
        """从当前表面快照修剪每一个超预算工具结果。

        每次替换除 content 外保留完整事件数据，引用被遮蔽节点以便重放恢复替换输入，
        并在正前方立即追加经 token-meter 为该节点计价的 compaction/prune 事件，
        使纯消费方无需逐节点状态即可减去。
        会话拒绝某次替换时抛错；本遍更早提交的替换仍耐久
        """
        节点列表=list(会话.surface.nodes)#先拷贝序号，追加事件会改变表面
        事件列表=会话.events
        #每个超预算工具结果先记影子价，再替换该表面节点
        记账=[]
        去掉码点=0
        for 序号 in 节点列表:
            事件=事件列表[序号]
            if 事件 is None or 事件.类型!='tool/result':
                continue
            原文=会话.派生事件消息(事件)
            修剪=自身.修剪内容(原文['content'])
            if 修剪 is None:
                continue
            新消息=消息工具.冻结消息(dict(原文,content=list(修剪.内容块)))
            会话.追加('compaction/prune',{
                'shadowedRange':{'start':序号,'end':序号},
                'shadowedSeqs':[序号],
                'shadowedTokenCount':自身.ctx.tokenMeter.计价消息(原文),
            })
            替换=会话.追加('tool/result',dict(事件.数据,message=新消息),{
                'surfaceOp':{'op':'replace','startSeq':序号,'endSeq':序号},
                'sourceEventSeqs':[序号],
            })
            数据=事件.数据
            消息来源=None
            if 'message' in 数据 and 'source' in 数据['message']:
                消息来源=数据['message']['source']
            调用标识=None
            if type(消息来源) is dict and 'callId' in 消息来源:
                调用标识=消息来源['callId']
            记账.append(修剪条目(序号,替换.序号,调用标识,修剪.修剪前,修剪.修剪后))
            去掉码点+=修剪.修剪前-修剪.修剪后
        return 修剪会话结果(tuple(记账),去掉码点)

default=工具结果修剪器#框架默认导出
