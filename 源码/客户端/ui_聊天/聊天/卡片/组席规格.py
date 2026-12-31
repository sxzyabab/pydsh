'过程组的只读形状、标题标签与读规格。份额只在这里读一次，渲染只读字段'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...存储 import 展开记录查询
if 仅类型检查:
    from ...应用 import 聊天状态

__all__=[
    '组席标题比较','组席规格','组席规格读取','组头规格',
    '标题最短毫秒','活动图标','进行标签','准备标签',
]

标题最短毫秒=150
活动图标=frozendict({
    'thinking':'think-14',
    'read':'browse-16',
    'readImage':'browse-16',
    'search':'search-16',
    'edit':'edit-16',
    'write':'edit-16',
    'commands':'api-14',
    'code':'code-16',
    'webSearch':'globe-14',
    'webFetch':'browse-16',
    'subagents':'agent-preset-16',
    'plan':'checklist-14',
    'questions':'question-14',
    'tools':'sparkle-16',
})
进行标签=frozendict({
    'thinking':'正在分析请求',
    'read':'正在读取文件',
    'readImage':'正在读取图片',
    'write':'正在写入文件',
    'search':'正在搜索代码',
    'edit':'正在编辑文件',
    'commands':'正在运行命令',
    'code':'正在运行代码',
    'webSearch':'正在搜索网页',
    'webFetch':'正在访问网页',
    'subagents':'正在协调子智能体',
    'plan':'正在更新计划',
    'questions':'等待你的操作',
    'tools':'正在调用工具',
})
准备标签=frozendict({
    'read':'准备读取文件',
    'readImage':'准备读取图片',
    'write':'准备写入文件',
    'search':'准备搜索代码',
    'edit':'准备编辑文件',
    'commands':'准备运行命令',
    'code':'准备运行代码',
    'webSearch':'准备搜索网页',
    'webFetch':'准备访问网页',
    'subagents':'准备协调子智能体',
    'plan':'准备更新计划',
    'questions':'准备提问',
    'tools':'准备调用工具',
})


class 组席标题比较:
    '组席标题的同一判断'
    @staticmethod
    def 同一标题(左:dict,右:dict)->bool:
        '活动、细节和是否准备中都一样'
        return (
            左['activity']==右['activity']
            and 左['detail']==右['detail']
            and 左['preparing']==右['preparing']
        )


@数据类(frozen=True)
class 组席规格:
    '成员空则不画。stepGrouping 缺席不分组，history 才按收束。collapseTiming 为 next-input 时推迟折叠。foldCompletedTurns 缺席为 False。无呈现时不强制展开。turnClosed 只看 False，interleaved 只认真值。外层已收起表示外层过程收着。'
    组键:object=None
    成员:tuple=()
    数据:object=None
    成组:bool=False
    推迟完成:bool=False
    折完成:bool=False
    外层已经收起:bool=False
    过程强制展开:bool=False
    过程规格:object=None
    首键:object=None
    策略:object=None
    翻译:object=None


class 组席规格读取:
    '组席份额的归一'
    @staticmethod
    def 读组席规格(属性:dict)->组席规格:
        '份额只在这里读一次，渲染只读字段'
        #组记录给出成员和数据，空列表整组不画
        组键=属性.get('groupKey')
        组存储=属性.get('groupStore')
        记录=None if 组存储 is None else 组存储.组(组键)
        成员=None if type(记录) is not dict else 记录.get('members')
        数据=None if type(记录) is not dict else 记录.get('data')
        if type(成员) is not list:
            成员=[]
        成员元组=tuple(成员)
        策略=属性.get('呈现')
        首键=''
        if len(成员元组)>0 and type(成员元组[0]) is dict:
            首键=成员元组[0].get('key','')

        #首节点决定是否在底部、过程槽和所在回合
        节点存储=属性.get('nodeStore')
        在底=False if 节点存储 is None else 节点存储.bottom(首键)
        推迟收=False
        if 在底 and 'deferCollapse' in 属性:
            推迟收=bool(属性['deferCollapse'])
        过程=None if 节点存储 is None else 节点存储.process(首键)
        回合位=None
        if 节点存储 is not None:
            首节点=节点存储.get(首键)
            if type(首节点) is dict:
                位置=首节点.get('location')
                if type(位置) is dict:
                    种类=位置.get('kind')
                    if 种类 in ('turn','step'):
                        回合位=位置.get('turn')

        #呈现快照决定成组、推迟折叠，以及是否折叠已完成回合
        成组=False
        推迟完成=False
        折完成=False
        if 策略 is not None:
            政策=策略.读快照()
            分组=政策.步骤分组
            开着=(
                type(回合位) is dict
                and 'status' in 回合位
                and 回合位['status']=='open'
            )
            成组=分组=='collapsed' or (分组=='history' and not 开着 and not 推迟收)
            推迟完成=政策.收起时机=='next-input'
            折完成=政策.折完成回合

        #收束原因、交错输入或回合未关会强制展开；外层收起再看存储里的开合
        原因=None
        if type(回合位) is dict and 'end' in 回合位:
            结束=回合位['end']
            if type(结束) is dict and 'data' in 结束:
                尾数据=结束['data'] if type(结束['data']) is dict else {}
                原因体=尾数据.get('reason')
                if type(原因体) is dict and 'kind' in 原因体:
                    原因=原因体['kind']
        过程强制展开=False
        if type(过程) is dict:
            过程强制展开=(
                ('turnClosed' in 过程 and 过程['turnClosed'] is False)
                or ('hasInterleavedInput' in 过程 and bool(过程['hasInterleavedInput']))
                or 原因 in ('aborted','interrupted','error')
            )
        规格=过程['spec'] if type(过程) is dict and 'spec' in 过程 else None
        已存开=False
        存储=属性.get('存储')
        if 存储 is not None and type(规格) is dict:
            def 选开(状态:聊天状态)->bool:
                '存储里的开合'
                return 展开记录查询.回合过程是否打开(状态,规格,推迟收)

            已存开=bool(选开(存储.读快照()))
        外层已经收起=(
            折完成
            and type(过程) is dict
            and ('turnClosed' in 过程 and bool(过程['turnClosed']))
            and type(规格) is dict
            and not 过程强制展开
            and not 已存开
        )
        翻译=属性.get('t')
        if not callable(翻译):
            翻译=None
        return 组席规格(
            组键=组键,
            成员=成员元组,
            数据=数据,
            成组=成组,
            推迟完成=推迟完成,
            折完成=折完成,
            外层已经收起=外层已经收起,
            过程强制展开=过程强制展开,
            过程规格=规格,
            首键=首键,
            策略=策略,
            翻译=翻译,
        )


@数据类(frozen=True)
class 组头规格:
    '过程组标题。活动缺席时按 thinking，闪烁只在进行中为真'
    标题:str='已完成分析'
    活动:str='thinking'
    闪烁:bool=False
