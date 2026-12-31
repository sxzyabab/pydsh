'回合过程节点。回合收束后的用时和过程折叠'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,span,text
lazy from ....ui_基础界面组件 import 描边图标集
lazy from ....ui_基础界面组件 import 组件
lazy from ...异常 import 聊天错误
lazy from ...约定.回合过程 import 回合过程契约
lazy from ..卡片.消息铬 import 消息时钟
lazy from .渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_回合过程节点视图 import 样式模块,所有样式 as 过程样式
lazy from ..样式_无障碍 import 样式模块 as 无障碍模块,所有样式 as 无障碍样式

__all__=['回合过程节点视图','所有样式']

所有样式=[*过程样式,*无障碍样式]


@数据类(frozen=True)
class 回合过程规格:
    '''一颗过程按钮的只读形状。
    node 缺席或不是回合、或回合还没收束时 可显示 为 False；
    turnProcess 缺席直接抛聊天错误，调用方用错了槽位；
    foldable 缺席按不可折叠；open 只在可折叠时有意义；
    hasContent 缺席时不写 aria-expanded。
    '''
    可显示:bool=False
    过程:object=None
    打开:bool=False
    可收:bool=False
    有内容:bool=False
    标签:str='已完成'
    播报:str='已完成'
    片列:tuple=()
    回合号:str=''
    消息数:str=''
    工具数:str=''
    子代理数:str=''


class 回合过程规格读取:
    '过程按钮份额的归一'
    @staticmethod
    def 取回合(节点:object)->dict|None:
        '只认回合或步骤位置上已经收束的回合'
        if type(节点) is not dict:
            return None
        位置=节点.get('location')
        if type(位置) is not dict:
            return None
        if 'kind' not in 位置 or 位置['kind'] not in ('turn','step'):
            return None
        回合=位置.get('turn')
        if type(回合) is not dict:
            return None
        if 'status' not in 回合 or 回合['status']!='closed':
            return None
        return 回合

    @staticmethod
    def 读回合过程规格(属性:dict)->回合过程规格:
        '份额只在这里读一次，渲染只读字段'
        #槽位没交过程就抛；没有已收束回合则按钮不显示
        过程=属性.get('turnProcess')
        if type(过程) is not dict:
            raise 聊天错误('turn-process node requires Turn process owner state')
        节点=属性.get('node')
        if type(节点) is not dict:
            节点={}
        回合=回合过程规格读取.取回合(节点)
        if 回合 is None:
            return 回合过程规格(过程=过程)

        #可收要可折叠、有内容，且该节点不是始终打开
        折叠=过程.get('foldable',False)
        打开=(not 折叠) or (过程.get('open',False))
        有内容=过程.get('hasContent',False)
        可收=bool(折叠 and 有内容 and not 回合过程契约.始终打开(节点))
        #中止或失败只改标签，其余才用起止时间算用时
        结束=回合.get('end')
        if type(结束) is not dict:
            结束={}
        原因数据=结束.get('data')
        if type(原因数据) is not dict:
            原因数据={}
        原因=原因数据.get('reason')
        if type(原因) is not dict:
            原因={}
        种类=原因.get('kind')
        已停=种类 in ('aborted','interrupted')
        经过=None
        起点=回合.get('start')
        if type(起点) is dict and type(结束) is dict:
            起时=起点.get('time',0)
            止时=结束.get('time',0)
            经过=max(1000,止时-起时)
        时长=None
        if 经过 is not None and not 已停 and 种类!='error':
            时长=消息时钟.格式化运行时长(经过)
        if 已停:
            标签='已停止'
            播报='已停止'
        elif 种类=='error':
            标签='处理失败'
            播报='处理失败'
        elif 时长 is None:
            标签='已完成'
            播报='已完成'
        else:
            标签='已完成，用时 '
            播报='已完成'
        片列=tuple(时长) if type(时长) is list else ()
        #回合号和三项计数从节点数据写入
        数据=节点.get('data')
        if type(数据) is not dict:
            数据={}
        return 回合过程规格(
            可显示=True,
            过程=过程,
            打开=bool(打开),
            可收=可收,
            有内容=bool(有内容),
            标签=标签,
            播报=播报,
            片列=片列,
            回合号=str(数据['turn']) if 'turn' in 数据 else 'None',
            消息数=str(数据['messageCount']) if 'messageCount' in 数据
            else 'None',
            工具数=str(数据['toolCallCount']) if 'toolCallCount' in 数据
            else 'None',
            子代理数=str(数据['subagentCount']) if 'subagentCount' in 数据
            else 'None',
        )


class 回合过程节点视图(组件):
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#收束事实与过程开合都从快照来

    def 点击_过程头(自身,事件:object=None):
        '翻转过程开合'
        过程=回合过程规格读取.读回合过程规格(自身.属性).过程
        if 过程 is None:
            return
        设开=过程.get('setOpen')
        if callable(设开):
            设开(not 回合过程规格读取.读回合过程规格(自身.属性).打开)

    def 计算标签(自身,规格:回合过程规格)->list:
        '用时数字与前后文字'
        子=[text(规格.标签)]
        for 段 in 规格.片列:
            文=段.文本
            if 段.数字:
                子.append(span({
                    'class':'durationNumber',
                    'data-dsh-css':样式模块,
                },text(文)))
            else:
                子.append(text(文))
        return 子

    def 渲染(自身)->object:
        '播报与同一颗按钮。可收时才挂箭头'
        规格=回合过程规格读取.读回合过程规格(自身.属性)
        #不可显示时不占位；可收才可点，有内容才标展开
        if not 规格.可显示:
            return span({'style':'display:contents'})
        钮属性={
            'type':'button',
            'class':'root',
            'data-dsh-css':样式模块,
            'data-turn-process':规格.回合号,
            'data-turn-process-messages':规格.消息数,
            'data-turn-process-tool-calls':规格.工具数,
            'data-turn-process-subagents':规格.子代理数,
            '被点击时':自身.点击_过程头,
        }
        if not 规格.可收:
            钮属性['disabled']=True
        if 规格.打开:
            钮属性['data-open']='true'
        if 规格.有内容:
            钮属性['aria-expanded']='true' if 规格.打开 else 'false'
        箭头位=span({})
        if 规格.可收:
            箭头=描边图标集.下箭头({'class':'chevron'})
            箭头位=span({},箭头)
        return span({'style':'display:contents'},
            span({
                'class':'visuallyHidden',
                'data-dsh-css':无障碍模块,
                'role':'status',
                'aria-live':'polite',
                'aria-atomic':'true',
            },text(规格.播报)),
            button(钮属性,
                span({'class':'label','data-dsh-css':样式模块},
                    *自身.计算标签(规格)),
                箭头位))
