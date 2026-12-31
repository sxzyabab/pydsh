from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span,text
lazy from ....ui_基础界面组件 import 具名图标
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 披露行样式模块 as 披露模块,披露行样式表 as 披露样式
lazy from ....ui_基础界面组件 import 文字闪烁样式模块 as 闪烁模块,文字闪烁所有样式 as 闪烁样式
lazy from ..视图与流程.上下文体 import 上下文形态选择,所有样式 as 上下文体样式
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_上下文注入行 import 样式模块,所有样式 as 注入样式

__all__=['上下文注入行','上下文消息节点视图','所有样式']

所有样式=[*注入样式,*披露样式,*闪烁样式,*上下文体样式]#头、折叠与正文三张表


@数据类(frozen=True)
class 注入规格:
    '''一条上下文注入的只读形状。
    content 缺席或不是列表时为空；producer 缺席或不是记录时为空表；
    单个工具变更不能展开，只有工具名单摘要或生产者标签才给折叠内容；
    form 缺席时按不透明体处理；t 缺席时用恒等翻译。
    '''
    标题:str='上下文注入'
    工具摘要:str|None=None
    工具块:tuple=()
    增加:tuple=()
    移除:tuple=()
    单个:object=None
    生产者:object=None
    召回:bool=False
    有折叠:bool=False
    形态:object=None
    可展:bool=True
    翻译:object=None
    内容:object=None
    来源:object=None


class 注入规格读取:
    '上下文注入份额的归一'
    @staticmethod
    def 恒等(键:str,参数:object=None)->str:
        '没有文字表时返回键'
        return 键

    @staticmethod
    def 工具名单(块表:list)->tuple|None:
        '整份都是工具增减才返回名单。否则返回 None'
        if len(块表)==0:
            return None
        for 块 in 块表:
            if type(块) is not dict:
                return None
            种类=块['type'] if 'type' in 块 else None
            if 种类 not in ('tool-addition','tool-removal'):
                return None
        增加=[]
        移除=[]
        for 块 in 块表:
            if 块['type']=='tool-addition':
                增加.append(块['toolName'] if 'toolName' in 块 else None)
            else:
                移除.append(块['toolName'] if 'toolName' in 块 else None)
        return 增加,移除

    @staticmethod
    def 读注入规格(属性:dict)->注入规格:
        '份额只在这里读一次，渲染只读字段'
        #入口先收内容、生产者、形态和翻译
        内容=属性['content'] if 'content' in 属性 and type(属性['content']) is list else []
        来源=属性['source'] if 'source' in 属性 else None
        生产者=属性['producer'] if 'producer' in 属性 and type(属性['producer']) is dict else {}
        形态=属性['form'] if 'form' in 属性 else None
        翻译=属性['t'] if 't' in 属性 else None
        if not callable(翻译):
            翻译=注入规格读取.恒等

        #整份都是工具增减才拆名单
        名单=注入规格读取.工具名单(内容)
        增加=[]
        移除=[]
        工具块=None
        if 名单 is not None:
            增加,移除=名单
            工具块=内容
        单个=None
        if 工具块 is not None and len(工具块)==1:
            单个=工具块[0]

        #标题按单个工具、成批、召回或普通注入取
        工具摘要=None
        if 工具块 is not None and 单个 is None:
            if len(增加)>0 and len(移除)>0:
                工具摘要='新增 '+str(len(增加))+' 个，移除 '+str(len(移除))+' 个'
            elif len(增加)>0:
                工具摘要='新增 '+str(len(增加))+' 个'
            else:
                工具摘要='移除 '+str(len(移除))+' 个'
        角色=生产者['role'] if 'role' in 生产者 else None
        if 单个 is not None:
            名=str(单个['toolName'] if 'toolName' in 单个 else '')
            种类=单个['type'] if 'type' in 单个 else None
            if 种类=='tool-addition':
                标题='已添加工具：'+名
            else:
                标题='已移除工具：'+名
        elif 工具块 is not None:
            标题='工具已更新'
        elif 角色=='recall':
            标题='跨会话召回'
        else:
            标题='上下文注入'

        #召回且没有工具块才标召回，摘要或标签才折叠
        召回=角色=='recall' and 工具块 is None
        标签=生产者['label'] if 'label' in 生产者 else None
        有折叠=工具摘要 is not None or (工具块 is None and 标签 is not None)
        return 注入规格(
            标题=标题,
            工具摘要=工具摘要,
            工具块=tuple(工具块) if 工具块 is not None else (),
            增加=tuple(增加),
            移除=tuple(移除),
            单个=单个,
            生产者=生产者,
            召回=召回,
            有折叠=有折叠,
            形态=形态,
            可展=单个 is None,
            翻译=翻译,
            内容=内容,
            来源=来源,
        )


class 上下文注入行(组件):
    '按生产者角色和形态画折叠的上下文'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#注入内容从节点数据来

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，开合留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False

    def 规格源(自身)->dict:
        '交给 读注入规格 的那一份。节点视图覆盖这里'
        return 自身.属性

    def 渲染(自身)->object:
        '头里是标题与折叠摘要，展开后接正文'
        #没有工具块才去选上下文体
        规格=注入规格读取.读注入规格(自身.规格源())
        选择=None
        if len(规格.工具块)==0:
            选择=上下文形态选择.选择上下文体(
                规格.形态,
                None,
                None,
                None,
                规格.内容,
                规格.来源,
                规格.翻译,
            )
        摘要=None if 选择 is None else 选择['summary']

        #头始终在；展开且可展才接正文
        子=[自身.计算头(规格,规格.可展 and 自身.打开,摘要)]
        if 自身.打开 and 规格.可展:
            体属性={
                'class':'body',
                'data-dsh-css':样式模块,
                'data-context-injection-body':'',
            }
            if 选择 is not None and 选择['rendered'] is not None:
                体属性['data-context-form']=选择['rendered']
            if 选择 is None:
                子.append(div(体属性,自身.计算工具变更(规格)))
            else:
                子.append(div(体属性,*(选择['body'] if 选择['body'] is not None else [])))
        return div({
            'class':'root','data-dsh-css':样式模块,
            'data-open':'true' if (规格.可展 and 自身.打开) else None,
        },*子)

    def 计算工具变更(自身,规格:注入规格)->object:
        '整份都是工具增减时只列名单'
        行=[]
        if len(规格.增加)>0:
            名=', '.join(str(项) for 项 in 规格.增加)
            行.append(div({},text('新增：'+名)))
        if len(规格.移除)>0:
            名=', '.join(str(项) for 项 in 规格.移除)
            行.append(div({},text('移除：'+名)))
        return div({'class':'toolChanges','data-dsh-css':样式模块},*行)

    def 计算头(自身,规格:注入规格,打开:bool,摘要:object)->object:
        '前导图标、标题与折叠摘要'
        前导=span({
            'class':'leading',
            'data-dsh-css':披露模块,
        },自身.计算图标(规格))
        行属性={
            'class':'row',
            'data-dsh-css':披露模块,
            'data-disclosure-row':'',
        }
        if 规格.可展:
            行属性['role']='button'
            行属性['tabIndex']=0
            行属性['aria-expanded']='true' if 打开 else 'false'
            行属性['被点击时']=自身.切换
            行属性['键按下时']=自身.键按下
        行=div(行属性,
            前导,
            span({'class':'root','data-dsh-css':闪烁模块},
                span({
                    'class':'root title',
                    'data-dsh-css':披露模块,
                },text(规格.标题)),
                自身.计算折叠(规格,摘要)))
        return div({
            'class':'header',
            'data-dsh-css':披露模块,
            'data-disclosure-header':'',
        },行)

    def 计算图标(自身,规格:注入规格)->object:
        '召回和普通注入用不同图标'
        if 规格.召回:
            return span({'data-context-recall-icon':''},text('会话'))
        return 具名图标.浏览16({})

    def 计算折叠(自身,规格:注入规格,摘要:object)->object:
        '折叠摘要。没有摘要就空着'
        if not 规格.有折叠:
            return span({})

        #工具摘要优先，否则挂生产者标签
        子=[span({
            'class':'sep',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        })]
        if 规格.工具摘要 is not None:
            子.append(span({'class':'summary','data-dsh-css':样式模块},
                text(规格.工具摘要)))
            return span({},*子)
        标签=规格.生产者['label'] if 'label' in 规格.生产者 else None
        子.append(span({
            'class':'source',
            'data-dsh-css':样式模块,
            'data-context-source':'',
        },text(str(标签))))
        if 摘要 is not None:
            子.append(span({
                'class':'sep',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            }))
            子.append(span({
                'class':'summary',
                'data-dsh-css':样式模块,
                'data-context-summary':'',
            },text(摘要)))
        return span({},*子)

    def 切换(自身,事件:object=None):
        '单个工具变更不能展开'
        if not 注入规格读取.读注入规格(自身.规格源()).可展:
            return
        自身.打开=not 自身.打开
        自身.刷新()

    def 键按下(自身,事件:object):
        '回车和空格也切换'
        if 事件 == None:
            return
        键=事件.key
        if 键!='Enter' and 键!=' ':
            return
        if 事件.preventDefault != None:
            事件.preventDefault()
        自身.切换()


class 上下文消息节点视图(上下文注入行):
    '注入上下文这一键'

    def 规格源(自身)->dict:
        '从节点数据里拆出内容、来源与形态'
        属性=自身.属性
        节点=属性['node'] if 'node' in 属性 and type(属性['node']) is dict else {}
        数据=节点['data'] if 'data' in 节点 and type(节点['data']) is dict else {}
        源={
            'content':数据['content'] if 'content' in 数据 else None,
            'source':数据['source'] if 'source' in 数据 else None,
            'producer':数据['producer'] if 'producer' in 数据 else None,
            'form':数据['form'] if 'form' in 数据 else None,
        }
        if 't' in 属性:
            源['t']=属性['t']
        return 源
