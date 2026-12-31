'手写路由上一行模型的推理档位：开关，然后每个档位一行'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,input,option,p,select,span
lazy from ..ui_基础界面组件 import 图标
lazy from ..ui_基础界面组件 import 开关标记
lazy from .编辑器页脚 import 样式模块

__all__=[
    '推理档','推理条目','模型推理强度规格','推理区','初始档位',
]

初始档位=('off','low','medium','high')


@dataclass(frozen=True)
class 推理档:
    '一个推理档位与它发给接口的参数值。参数值为 None 表示不发送'
    档位:str='off'
    参数值:object=None

    @staticmethod
    def 默认参数值(档位:str)->str|None:
        'Off 不发送值。其余档位默认就把档位名发给接口'
        if 档位=='off':
            return None
        return 档位

    @classmethod
    def 从对(类,对:tuple)->推理档:
        '把存下来的 (档位, 参数值) 一对收成档位'
        return 类(档位=对[0],参数值=对[1])

    def 接受(自身)->bool:
        '非空字符串可以。Off 也可以不带值'
        if type(自身.参数值) is str:
            return len(自身.参数值)>0
        return 自身.参数值 is None and 自身.档位=='off'

    def 是思考档(自身)->bool:
        'Off 以外的档位都要真的发一个参数值'
        return 自身.档位!='off'


@dataclass(frozen=True)
class 推理条目:
    '''一行模型的推理档位声明，按存下来的顺序。
    档列是空元组表示开着但一档都没有；None 形态由调用方另行表示没有这份声明'''
    档列:tuple=()

    @classmethod
    def 从值(类,值:object)->推理条目|None:
        '按存下来的顺序读档位。值缺席或不是对象时没有这份声明，空值表示开着但一档都没有'
        if 值 == None:
            return 类()
        if type(值) is not dict:
            return None
        档列=[]
        for 档位,参数值 in 值.items():
            档列.append(推理档(档位=档位,参数值=参数值))
        return 类(档列=tuple(档列))

    @classmethod
    def 从原始(类,值:object)->推理条目|None:
        '份额里的条目。None 表示没有声明，列表或元组收成档位'
        if 值 == None:
            return None
        if type(值) is 类:
            return 值
        if type(值) is list or type(值) is tuple:
            档列=[]
            for 对 in 值:
                档列.append(推理档.从对(对))
            return 类(档列=tuple(档列))
        return None

    def 成字典(自身)->dict:
        '写回 reasoningEfforts 的键值表'
        结果={}
        for 档 in 自身.档列:
            结果[档.档位]=档.参数值
        return 结果

    def 已用(自身)->tuple:
        '已经占用的档位，按存的顺序'
        结果=[]
        for 档 in 自身.档列:
            结果.append(档.档位)
        return tuple(结果)

    def 有(自身,档位:str)->bool:
        '这个档位已经用过'
        for 档 in 自身.档列:
            if 档.档位==档位:
                return True
        return False

    def 有思考(自身)->bool:
        '至少有一个 Off 以外的档位'
        for 档 in 自身.档列:
            if 档.是思考档() is True:
                return True
        return False

    def 非法(自身)->bool:
        '有档位的参数值不符合适配器约定'
        for 档 in 自身.档列:
            if 档.接受() is not True:
                return True
        return False

    def 换档(自身,序号:int,档位:str)->推理条目:
        '换档时两个思考档之间的自定义拼写带着走，经过 Off 就重置'
        旧=自身.档列[序号]
        带走=(
            type(旧.参数值) is str and len(旧.参数值)>0
            and 旧.参数值!=旧.档位 and 旧.档位!='off' and 档位!='off'
        )
        参数值=旧.参数值 if 带走 else 推理档.默认参数值(档位)
        return 自身.换(序号,推理档(档位=档位,参数值=参数值))

    def 落值(自身,序号:int,文本:str)->推理条目:
        '提交时落定。空的按这一档的默认值'
        档=自身.档列[序号]
        修剪=文本.strip()
        参数值=推理档.默认参数值(档.档位) if len(修剪)==0 else 修剪
        if 参数值==档.参数值:
            return 自身
        return 自身.换(序号,推理档(档位=档.档位,参数值=参数值))

    def 换(自身,序号:int,档:推理档)->推理条目:
        '替换第几项，其余原样'
        档列=[]
        下标=0
        for 项 in 自身.档列:
            if 下标==序号:
                档列.append(档)
            else:
                档列.append(项)
            下标=下标+1
        return 推理条目(档列=tuple(档列))

    def 去行(自身,序号:int)->推理条目:
        '去掉这一档'
        档列=[]
        下标=0
        for 项 in 自身.档列:
            if 下标!=序号:
                档列.append(项)
            下标=下标+1
        return 推理条目(档列=tuple(档列))

    def 加档(自身,可选档位:tuple)->推理条目|None:
        '优先加上比现有更高的下一档。没有可加的档位时是 None'
        最高=-1
        for 档位 in 自身.已用():
            if 档位 in 可选档位:
                下标=可选档位.index(档位)
                if 下标>最高:
                    最高=下标
        选中=None
        下标=0
        for 候选 in 可选档位:
            if 下标>最高 and 自身.有(候选) is not True:
                选中=候选
                break
            下标=下标+1
        if 选中 is None:
            for 候选 in 可选档位:
                if 自身.有(候选) is not True:
                    选中=候选
                    break
        if 选中 is None:
            return None
        return 推理条目(档列=自身.档列+(
            推理档(档位=选中,参数值=推理档.默认参数值(选中)),))

    def 打开(自身,可选档位:tuple)->推理条目:
        '打开时放上 Off 和常见三档里 schema 有的那些'
        档列=[]
        for 档位 in 初始档位:
            if 档位 in 可选档位:
                档列.append(推理档(档位=档位,参数值=推理档.默认参数值(档位)))
        return 推理条目(档列=tuple(档列))


@dataclass(frozen=True)
class 模型推理强度规格:
    '''一行推理档位的只读形状。
    levels 是 schema 允许的档位；
    条目为 None 表示没有这份声明，空档列表示开着但一档都没有；
    disabled 缺席时不禁用；
    position 缺席时无障碍名不带序号；
    onChange 必需，收到 None 或新的推理条目。'''
    档位:tuple=()
    条目:object=None
    禁用:bool=False
    位置:object=None
    变更:可调用=None

    @classmethod
    def 从原始(类,属性:object)->模型推理强度规格:
        '外部份额只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('模型推理强度份额必须是 dict')
        档位=属性['levels'] if 'levels' in 属性 else ()
        if type(档位) is not list and type(档位) is not tuple:
            档位=()
        条目=None
        if '条目' in 属性:
            条目=推理条目.从原始(属性['条目'])
        if 属性.get('onChange') is None:
            raise ValueError('模型推理强度份额缺少 onChange')
        return 类(
            档位=tuple(档位),
            条目=条目,
            禁用=属性.get('disabled') is True,
            位置=属性.get('position'),
            变更=属性['onChange'],
        )

    def 标题(自身)->str:
        '这一组的无障碍名'
        标题='推理等级'
        if 自身.位置 != None:
            标题=标题+' '+str(自身.位置)
        return 标题

    def 造切换(自身)->可调用:
        '开关回调。打开时放上 Off 和常见三档里 schema 有的那些'
        def 切换(开:object):
            '收到开关态'
            if 开 is True:
                自身.变更(推理条目().打开(自身.档位))
                return
            自身.变更(None)
        return 切换

    def 造换档(自身,序号:int,档位:str)->可调用:
        '这一行的换档回调'
        def 换档(事件:object):
            '收到新的档位'
            自身.变更(自身.条目.换档(序号,事件.target.value))
        return 换档

    def 造落值(自身,序号:int)->可调用:
        '这一行的提交回调'
        def 落值(事件:object):
            '收到这一格的提交'
            自身.变更(自身.条目.落值(序号,事件.target.value))
        return 落值

    def 造删行(自身,序号:int)->可调用:
        '这一行的删除回调'
        def 删行(事件:object=None):
            '点删除'
            自身.变更(自身.条目.去行(序号))
        return 删行

    def 造加档(自身)->可调用:
        '添加钮的回调。没有可加的档位时不通知外层'
        def 加档(事件:object=None):
            '点添加档位'
            下一条=自身.条目.加档(自身.档位)
            if 下一条 is not None:
                自身.变更(下一条)
        return 加档

    def 满了(自身)->bool:
        'schema 的档位都用过了'
        for 档位 in 自身.档位:
            if 自身.条目.有(档位) is not True:
                return False
        return True


class 推理区(div):
    '开关、档位行与添加钮，整组一棵。所有键入都等提交才写回，键入中途不换节点'

    def __init__(自身,属性:object):
        规格=模型推理强度规格.从原始(属性)
        标题=规格.标题()
        子节点=[div(
            {'class':'modelReasoningHead','data-dsh-css':样式模块},
            span(
                {'class':'modelFieldLabel modelReasoningLabel',
                 'data-dsh-css':样式模块},
                '推理等级',
            ),
            开关标记(
                选中=规格.条目 is not None,
                禁用=规格.禁用,
                标签=标题,
                变更=规格.造切换(),
            ),
        )]
        if 规格.条目 is not None:
            子节点.extend(自身.档位区子节点(规格))
        super().__init__({
            'class':'modelReasoning',
            'data-dsh-css':样式模块,
            'role':'group',
            'aria-label':标题,
        },*子节点)

    def 档位区子节点(自身,规格:模型推理强度规格)->list:
        '已声明时的表头、各行、错误与添加钮'
        子节点=[]
        if len(规格.条目.档列)>0:
            子节点.append(div(
                {'class':'modelReasoningRow','data-dsh-css':样式模块,
                 'aria-hidden':'true'},
                span({'class':'modelFieldLabel','data-dsh-css':样式模块},
                    '档位'),
                span({'class':'modelFieldLabel','data-dsh-css':样式模块},
                    'API 参数值'),
            ))
        序号=0
        for 档 in 规格.条目.档列:
            子节点.append(档位行(规格,档,序号))
            序号=序号+1
        #参数值不合法优先于缺思考档，两种错误只显示一条
        if 规格.条目.非法() is True:
            子节点.append(p({'class':'error','data-dsh-css':样式模块},
                '关闭以外的档位都需要填写 API 参数值，且参数值不能为空字符串。'))
        elif 规格.条目.有思考() is not True:
            子节点.append(p({'class':'error','data-dsh-css':样式模块},
                '至少添加一个关闭以外的档位；不需要思考请关闭推理等级。'))
        加属性={
            'type':'button',
            'class':'addModelButton',
            'data-dsh-css':样式模块,
            '被点击时':规格.造加档(),
        }
        if 规格.禁用 is True or 规格.满了() is True:
            加属性['disabled']=True
        加子=[]
        加档图标=图标('plus-16',{'size':14})
        if 加档图标 is not None:
            加子.append(加档图标)
        加子.append('添加档位')
        子节点.append(button(加属性,*加子))
        return 子节点


class 档位行(div):
    '一行：档位选择、参数值输入与删除'

    def __init__(自身,规格:模型推理强度规格,档:推理档,序号:int):
        #已占用的档位不再给别的行。off 的参数值锁死
        可选=[]
        if 档.档位 not in 规格.档位:
            可选.append(档.档位)
        for 候选 in 规格.档位:
            if 候选==档.档位 or 规格.条目.有(候选) is not True:
                可选.append(候选)
        项列=[]
        for 候选 in 可选:
            项列.append(option({'value':候选},候选))
        选属性={
            'class':'input selectInput',
            'data-dsh-css':样式模块,
            'value':档.档位,
            'aria-label':'档位'+' '+str(序号+1),
            '已变更时':规格.造换档(序号,档.档位),
        }
        if 规格.禁用 is True:
            选属性['disabled']=True
        框属性={
            'class':'input modelReasoningValueInput',
            'data-dsh-css':样式模块,
            'type':'text',
            'value':'' if type(档.参数值) is not str else 档.参数值,
            'placeholder':'关闭思考' if 档.档位=='off' else 档.档位,
            'aria-label':档.档位+' '+'API 参数值',
            '已变更时':规格.造落值(序号),
        }
        if 档.接受() is not True:
            框属性['aria-invalid']='true'
        if 规格.禁用 is True or 档.档位=='off':
            框属性['disabled']=True
        删属性={
            'type':'button',
            'class':'iconButton iconButtonDanger',
            'data-dsh-css':样式模块,
            'aria-label':'删除档位'+' '+档.档位,
            'title':'删除档位',
            '被点击时':规格.造删行(序号),
        }
        if 规格.禁用 is True:
            删属性['disabled']=True
        删子=[]
        删档图标=图标('trash-16',{'size':14})
        if 删档图标 is not None:
            删子.append(删档图标)
        super().__init__(
            {'class':'modelReasoningRow','data-dsh-css':样式模块},
            select(选属性,*项列),
            input(框属性),
            button(删属性,*删子),
        )
