'助手正文节点。把流式、定稿和中断都交给同一份 Markdown'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ..行与项.助手Markdown import 助手Markdown
lazy from .渲染条目 import 聊天变了,会话变了,投影变了
lazy from ....ui_基础界面组件 import 组件

__all__=['助手节点视图','所有样式']

所有样式=助手Markdown.__样式表__


@数据类(frozen=True)
class 助手节点规格:
    '''一条助手步的只读形状。
    node 缺席或不是记录时按空节点处理；
    data 缺席按空表；location 只有 turn 或 step 才读回合；
    turn-tail 缺席时不解析文件提及；
    turnProcess 缺席时不给推理行隐藏。
    '''
    块表:object=None
    组部分:object=None
    流式:bool=False
    中断:bool=False
    推理隐:bool=False
    载图:object=None
    渲染槽:object=None
    呈现:object=None
    翻译:object=None
    提及:object=None


class 助手节点规格读取:
    '助手步份额的归一'
    @staticmethod
    def 读助手节点规格(属性:dict)->助手节点规格:
        '份额只在这里读一次，渲染只读字段'
        #节点、数据和位置先收成回合；不在回合或步骤上就没有回合
        节点=属性.get('node')
        if type(节点) is not dict:
            节点={}
        数据=节点.get('data')
        if type(数据) is not dict:
            数据={}
        位置=节点.get('location')
        if type(位置) is not dict:
            位置={}
        回合=None
        if 'kind' in 位置 and 位置['kind'] in ('turn','step'):
            候选=位置.get('turn')
            if type(候选) is dict:
                回合=候选

        #回合已收束且末节点对上时，才把属主交给文件提及
        取尾=属性.get('回合数据')
        if not callable(取尾):
            取尾=None
        尾=取尾('turn-tail') if callable(取尾) else None
        属主=None
        终=数据.get('finalNode')
        if type(终) is not dict:
            终=None
        收束=None
        if type(尾) is dict and 'closing' in 尾:
            收到=尾['closing']
            if type(收到) is dict:
                收束=收到
        终尾=收束['finalNode'] if 收束 is not None and 'finalNode' in 收束 else None
        if type(终尾) is not dict:
            终尾=None
        if 回合 is not None and 'status' in 回合 and 回合['status']=='closed':
            if 终 is not None and 终尾 is not None:
                if ('seq' in 终尾 and 'seq' in 终
                        and 终尾['seq']==终['seq']):
                    属主={
                        'turn':回合,
                        'seq':终['seq'],
                        'openFile':属性.get('openFile'),
                    }
        提及=None
        收提及=属性.get('fileMentions')
        if 属主 is not None and callable(收提及):
            提及=收提及(属主)

        #过程可折叠、答步对上、内联且没收开时，推理行隐藏
        过程=属性.get('turnProcess')
        if type(过程) is not dict:
            过程=None
        规格=None
        if 过程 is not None and 'spec' in 过程:
            候选=过程['spec']
            if type(候选) is dict:
                规格=候选
        推理隐=False
        if 过程 is not None and 规格 is not None:
            折叠=过程.get('foldable',False)
            答步=规格.get('answerStep')
            内联=规格.get('inlineReasoning',False)
            打开=过程.get('open',False)
            if 折叠 and 'step' in 数据 and 答步==数据['step']:
                if 内联 and not 打开:
                    推理隐=True

        #运行中算流式，被打断算中断
        呈现=属性.get('呈现')
        状态=数据.get('status')
        块表=数据.get('blocks')
        return 助手节点规格(
            块表=块表,
            组部分=属性.get('groupPart'),
            流式=状态=='running',
            中断=状态=='interrupted',
            推理隐=推理隐,
            载图=属性.get('loadImage'),
            渲染槽=属性.get('renderSlot'),
            呈现=呈现,
            翻译=属性.get('t'),
            提及=提及,
        )


class 助手节点视图(组件):
    '流式、定稿和中断共用一个渲染器'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#正文块与回合收束都从节点数据来

    def 子组件(自身)->tuple:
        '正文是一份 Markdown。根不产生盒子，正文直接参与父布局'
        规格=助手节点规格读取.读助手节点规格(自身.属性)
        return (('正文',助手Markdown,{
            'blocks':规格.块表,
            'groupPart':规格.组部分,
            'streaming':规格.流式,
            'interrupted':规格.中断,
            'loadImage':规格.载图,
            'reasoningHidden':规格.推理隐,
            '呈现':规格.呈现,
            'renderSlot':规格.渲染槽,
            'mentions':规格.提及,
            't':规格.翻译,
        }),)

    def 渲染(自身)->object:
        '只放正文的坑。渲染器还没建坑时这一轮是空的'
        坑=自身.取坑('正文')
        子=[] if 坑 == None else [坑]
        return div({'style':'display:contents'},*子)
