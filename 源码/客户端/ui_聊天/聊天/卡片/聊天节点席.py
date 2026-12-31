'''聊天节点席：订阅一个稳定键，套上回合过程显隐，再交给槽位渲染'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ....ui_基础界面组件 import 结构化块
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_渲染器 import 页面节点工具
lazy from ...存储 import 展开记录查询
lazy from ...约定.回合过程 import 回合过程契约
lazy from ...约定.组树 import 组树位置
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_聊天视图 import 样式模块,所有样式
if 仅类型检查:
    from ...应用 import 聊天状态

__all__=[
    '聊天节点席','节点席规格','节点席规格读取','节点席位置','所有样式',
]

#写进页面的流程种类标记。只有这四类被样式与滚动排除认，其余种类不写进页面
流种类=frozendict({
    'turn-process':'turn-process',
    'user':'user',
    'steering':'steering',
    'turn-trigger':'turn-trigger',
})


class 节点席位置:
    '节点席的回合数据与回合号读取'
    @staticmethod
    def 回合数据自(节点:object)->object:
        '回合或步骤位置上的回合数据存储'
        if type(节点) is not dict:
            return None
        位置=节点.get('location')
        if type(位置) is not dict:
            return None
        种类=位置.get('kind')
        if 种类 not in ('turn','step'):
            return None
        回合=位置.get('turn')
        if type(回合) is dict:
            return 回合.get('data')
        return None

    @staticmethod
    def 回合号自(节点:object)->object:
        '节点落在哪一回合'
        if type(节点) is not dict:
            return None
        位置=节点.get('location')
        if type(位置) is not dict:
            return None
        种类=位置.get('kind')
        if 种类 not in ('turn','step'):
            return None
        回合=位置.get('turn')
        if type(回合) is dict:
            return 回合.get('turn')
        return None


@数据类(frozen=True)
class 节点席规格:
    '''一个聊天节点的只读形状。
    node 缺席或不是记录时整席不画；
    groupPart 缺席表示正文节点；
    没有过程呈现时 turnClosed 视为未结束；
    hasInterleavedInput 与 turnClosed 只看显式值；
    foldCompletedTurns 缺席按 False，不折叠完成回合；
    成员判定需要 anchorSeq 与 processStartSeq 都在；
    compactAnswer 只在答案可以折叠且过程收起时生效。
    '''
    节点:object=None
    节点键:object=None
    种类:str=''
    组内部分:object=None
    回合号:object=None
    进行中:bool=False
    交错:bool=False
    过程强制展开:bool=False
    过程已经展开:bool=False
    可以折叠:bool=False
    成员:bool=False
    答案:bool=False
    是过程或答案:bool=False
    有内容:bool=False
    过程已经隐藏:bool=False
    紧凑答案:bool=False
    控件失活:bool=False
    过程规格:object=None
    流键:object=None
    策略:object=None
    翻译:object=None


class 节点席规格读取:
    '节点席份额的归一'
    @staticmethod
    def 读节点席规格(属性:dict)->节点席规格:
        '份额只在这里读一次，渲染只读字段'
        #节点不是记录就只留键返回，整席不画
        键=属性.get('nodeKey')
        节点存储=属性.get('nodeStore')
        节点=None if 节点存储 is None else 节点存储.get(键)
        if type(节点) is not dict:
            return 节点席规格(节点键=键)
        组分=属性.get('groupPart')
        呈现=None if 节点存储 is None else 节点存储.process(键)
        规格=呈现['spec'] if type(呈现) is dict and 'spec' in 呈现 else None
        在底=False if 节点存储 is None else 节点存储.bottom(键)
        推迟=False
        if 在底 and 'deferCollapse' in 属性:
            推迟=bool(属性['deferCollapse'])
        存储=属性.get('存储')
        已存开=False
        if 存储 is not None and type(规格) is dict:
            def 选开(状态:聊天状态)->bool:
                '读者对这一过程的开合'
                return 展开记录查询.回合过程是否打开(状态,规格,推迟)

            已存开=bool(选开(存储.读快照()))

        #显式未结束或交错才算进行中，始终打开也强制展开
        进行中=False
        if type(呈现) is dict and 'turnClosed' in 呈现:
            进行中=呈现['turnClosed'] is False
        交错=False
        if type(呈现) is dict and 'hasInterleavedInput' in 呈现:
            交错=bool(呈现['hasInterleavedInput'])
        过程强制展开=进行中 or 交错 or 回合过程契约.始终打开(节点)
        过程已经展开=过程强制展开 or 已存开
        策略=属性.get('呈现')
        折完成=False
        if 策略 is not None:
            政策=策略.读快照()
            折完成=bool(政策.折完成回合)
        呈现回合=呈现['turn'] if type(呈现) is dict and 'turn' in 呈现 else None
        规格回合=规格['turn'] if type(规格) is dict and 'turn' in 规格 else None
        开局=False
        if type(呈现) is dict:
            开局=(
                ('turnStarted' in 呈现 and bool(呈现['turnStarted']))
                or ('turnClosed' in 呈现 and bool(呈现['turnClosed']))
            )
        窗口就绪=(
            type(规格) is dict
            and type(呈现) is dict
            and 折完成
            and 呈现回合==规格回合
            and 开局
        )
        种类=节点.get('kind','')
        数据=节点['data'] if 'data' in 节点 and type(节点['data']) is dict else {}
        答案步=规格['answerStep'] if type(规格) is dict and 'answerStep' in 规格 else None
        节点锚=节点.get('anchorSeq')
        起始=(
            规格['processStartSeq']
            if type(规格) is dict and 'processStartSeq' in 规格
            else None
        )
        答案锚=(
            规格['answerAnchorSeq']
            if type(规格) is dict and 'answerAnchorSeq' in 规格
            else None
        )
        #窗口就绪且锚序不早于过程起点才进成员；进行中、答案前，或答案步上的推理
        成员=False
        if (
            窗口就绪
            and not 组树位置.在该层或更外(节点,'turn')
            and 节点锚 is not None
            and 起始 is not None
            and 节点锚>=起始
        ):
            if 进行中 or 答案锚 is None or 节点锚<答案锚:
                成员=True
            elif (
                组分=='reasoning'
                and 种类=='assistant-step'
                and ('step' in 数据 and 数据['step']==答案步)
            ):
                成员=True
        答案=(
            窗口就绪
            and not 进行中
            and 组分!='reasoning'
            and 种类=='assistant-step'
            and ('step' in 数据 and 数据['step']==答案步)
        )
        是过程或答案=种类=='turn-process' or 答案
        可以折叠=窗口就绪 and (进行中 or 成员 or 是过程或答案)
        有内容=False
        if type(规格) is dict and not 交错 and type(呈现) is dict:
            外部=(
                'hasExternalProcess' in 呈现
                and bool(呈现['hasExternalProcess'])
            )
            内联=(
                'inlineReasoning' in 规格
                and bool(规格['inlineReasoning'])
            )
            有内容=外部 or 内联
        控件失活=种类=='turn-process' and 折完成 and not 可以折叠
        #可以折叠且过程没收开时，才采用紧凑答案并隐藏成员
        紧凑答案=False
        if 答案 and 可以折叠 and type(呈现) is dict and not 过程已经展开:
            紧凑答案=bool(呈现.get('compactAnswer'))
        过程已经隐藏=控件失活 or (可以折叠 and 成员 and not 过程已经展开)
        #正文和回复沿用节点键，其余组分把键和组分编在一起
        if 组分 is None or 组分=='response':
            流键=键
        else:
            流键=json.dumps([键,组分],ensure_ascii=False,separators=(',',':'))
        翻译=属性.get('t')
        if not callable(翻译):
            翻译=None
        return 节点席规格(
            节点=节点,
            节点键=键,
            种类=种类,
            组内部分=组分,
            回合号=节点席位置.回合号自(节点),
            进行中=进行中,
            交错=交错,
            过程强制展开=过程强制展开,
            过程已经展开=过程已经展开,
            可以折叠=可以折叠,
            成员=成员,
            答案=答案,
            是过程或答案=是过程或答案,
            有内容=有内容,
            过程已经隐藏=过程已经隐藏,
            紧凑答案=紧凑答案,
            控件失活=控件失活,
            过程规格=规格,
            流键=流键,
            策略=策略,
            翻译=翻译,
        )


class 聊天节点席(组件):
    '订阅一个稳定键，套上回合过程显隐，再交给对应渲染器'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#节点与过程都从这几份快照现读

    def 子组件(自身)->tuple:
        '未知节点用 JSON 块留下原始数据，占最后一格'
        规格=节点席规格读取.读节点席规格(自身.属性)
        if type(规格.节点) is not dict:
            return ()

        def 截断(总:int)->str:
            '截断脚'
            return f'… 已截断，共 {总} 字符'

        return (('回退',结构化块,{
            'label':'未知 surface 事件：'+str(规格.种类),
            'payload':规格.节点.get('data'),
            'truncatedLabel':截断,
        }),)

    def 渲染(自身)->object:
        '槽位画出的节点按顺序排。槽位没画出来时退回 JSON 块'
        规格=节点席规格读取.读节点席规格(自身.属性)
        属性={
            'class':'flowItem','data-dsh-css':样式模块,
            'hidden':True if type(规格.节点) is not dict else None,
            'data-chat-anchor-key':'',
            'data-chat-flow-key':'',
            'data-chat-node-key':'',
        }
        #这四类是样式与滚动排除要认的静态标记，种类值本身不写进页面
        属性['data-chat-flow-kind']=流种类.get(规格.种类)
        属性['data-chat-paging-anchor']='' if 规格.种类!='turn-process' else None
        #间距样式只认 response 这一档
        属性['data-chat-group-part']='response' if 规格.组内部分=='response' else None
        属性['data-chat-turn']='' if 规格.回合号 is not None else None
        属性['data-turn-process-answer']='' if 规格.紧凑答案 else None
        if 规格.过程已经隐藏:
            #until-found 让页内查找能命中收起的过程，命中时由浏览器发 匹配前时
            属性['hidden']='until-found'
            属性['匹配前时']=自身.揭开
        if type(规格.节点) is not dict:
            return div(属性)
        槽=自身.属性.get('renderSlot')
        节点=[]
        if callable(槽):
            节点=页面节点工具.收集节点(槽(
                'conversation.chat.node',
                自身.计算属主(规格),
                {'entryKey':规格.种类},
            ))
        if len(节点)==0:
            回退=自身.取坑('回退')
            if 回退 != None:
                节点=[回退]
        return div(属性,*节点)

    def 计算属主(自身,规格:节点席规格)->dict:
        '交给槽位的业务读数与节点本地的读法'
        属性=自身.属性
        过程面=None
        if type(规格.过程规格) is dict:
            过程面={
                'spec':规格.过程规格,
                'foldable':规格.可以折叠,
                'hasContent':规格.有内容,
                'open':规格.过程已经展开,
                'setOpen':自身.设开,
            }
        属主={
            'node':规格.节点,
            'cwd':属性.get('cwd'),
            'openFile':属性.get('openFile'),
            'inspectCall':属性.get('inspectCall'),
            'forkAt':属性.get('forkAt'),
            'loadImage':属性.get('loadImage'),
            'fileMentions':属性.get('fileMentions'),
            'turnProcess':过程面,
            'renderSlot':属性.get('renderSlot'),
            'renderFactorySlot':属性.get('renderFactorySlot'),
            '聊天目标':属性.get('聊天目标'),
            '存储':属性.get('存储'),
            '呈现':规格.策略,
        }
        if 规格.组内部分 is not None:
            属主['groupPart']=规格.组内部分
        return 属主

    def 设开(自身,打开:bool):
        '写回这一回答代的开合'
        规格=节点席规格读取.读节点席规格(自身.属性)
        过程=规格.过程规格
        if type(过程) is not dict or 规格.过程强制展开:
            return
        动作=自身.属性.get('存储')
        if 动作 is None:
            return
        设=动作.设置回合过程打开
        if not callable(设):
            return
        回合=过程.get('turn')
        步=过程.get('answerStep')
        设(回合,步 or 0,打开)

    def 揭开(自身,事件:object=None):
        '成员被找到时打开过程'
        if 节点席规格读取.读节点席规格(自身.属性).成员:
            自身.设开(True)
