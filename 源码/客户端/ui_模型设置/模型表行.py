'一行模型：标识、显示名，展开后是容量和输入类型'
from dataclasses import dataclass
from collections.abc import Callable as 可调用
from pywebbridge.元素 import button,div,input,label,span
from ..ui_基础界面组件 import 图标
from .模型输入类型 import 输入类型
from .模型推理强度 import 推理区,读推理条目
from .编辑器页脚 import 样式模块

__all__=[
    '模型行数据','读模型行','模型表行规格','读模型表行规格','模型行',
    '文本框','容量框','展开钮','删除钮',
    '写输入类型',
]


@dataclass(frozen=True)
class 模型行数据:
    '一行模型的只读事实。输入与推理条目都已按字段归一'
    标识:object=None
    名称:object=None
    上下文窗口:object=None
    最大输出:object=None
    输入:object=None
    推理条目:object=None


def 读模型行(模型,输入字段):
    '把一个模型字典收成只读事实。缺席字段按 None，列表收成元组'
    if type(模型) is not dict:
        模型={}
    标识=模型.get('id')
    名称=模型.get('name')
    上下文窗口=模型.get('contextWindow')
    最大输出=模型.get('maxTokens')
    输入=None
    if type(输入字段) is str:
        原值=模型.get(输入字段)
        if type(原值) is list or type(原值) is tuple:
            if len(原值)>0:
                输入=tuple(原值)
    return 模型行数据(
        标识=标识,
        名称=名称,
        上下文窗口=上下文窗口,
        最大输出=最大输出,
        输入=输入,
        推理条目=读推理条目(模型),
    )


def 写输入类型(模型,字段,已选):
    '把新的输入类型写进行。DeepSeek 去掉图片时同时丢掉图片限额'
    下一=dict(模型)
    下一[字段]=list(已选)
    if 字段=='inputModalities' and 'image' not in 已选:
        if 'imagePixelBudget' in 下一:
            del 下一['imagePixelBudget']
        if 'imageMaxBytes' in 下一:
            del 下一['imageMaxBytes']
    return 下一


@dataclass(frozen=True)
class 模型表行规格:
    '''一行模型的只读形状。
    model 缺席或不是对象时按空行；
    position 缺席时无障碍名不带序号；
    disabled 与 expanded 缺席时为假；
    inputField 缺席时是 input，inputFallback 缺席时没有继承值；
    inputLoading 为真时输入类型不可改；
    reasoningLevels 缺席时没有推理档位；
    字段变更、输入变更、推理变更、展开与删除回调都必需。'''
    模型:模型行数据=模型行数据()
    位置:object=None
    禁用:bool=False
    展开:bool=False
    输入字段:str='input'
    输入回退:object=None
    输入载入中:bool=False
    推理档位:tuple=()
    上下文窗口值:object=None
    上下文窗口占位:str=''
    上下文窗口变更:可调用=None
    最大输出值:object=None
    最大输出占位:str=''
    最大输出变更:可调用=None
    字段变更:可调用=None
    标识落定:object=None
    输入变更:可调用=None
    推理变更:可调用=None
    展开切换:可调用=None
    删除:可调用=None


def 读容量件(属性,字段):
    '读出容量字段的值、占位与回调。缺席时值是 None，占位是空串'
    容=属性.get(字段)
    if type(容) is not dict:
        return (None,'',None)
    值=容.get('value')
    占位=''
    原占位=容.get('placeholder')
    if 原占位 != None:
        占位=str(原占位)
    return (值,占位,容.get('onChange'))


def 读模型表行规格(属性):
    '外部份额只在这里读一次，缺席语义见 模型表行规格'
    if type(属性) is not dict:
        raise TypeError('模型表行份额必须是 dict')
    for 键 in ('onFieldChange','onInputChange','onReasoningChange',
               'onToggle','onRemove'):
        if 属性.get(键) is None:
            raise ValueError('模型表行份额缺少 '+键)
    #输入字段缺席时用 input。回退只有列表才留下
    输入字段=属性.get('inputField')
    if type(输入字段) is not str:
        输入字段='input'
    输入回退=None
    回退=属性.get('inputFallback')
    if type(回退) is list or type(回退) is tuple:
        输入回退=tuple(回退)
    推理档位=属性.get('reasoningLevels',())
    if type(推理档位) is not list and type(推理档位) is not tuple:
        推理档位=()
    上下文值,上下文占位,上下文变更=读容量件(属性,'contextWindow')
    最大输出值,最大输出占位,最大输出变更=读容量件(属性,'maxTokens')
    return 模型表行规格(
        模型=读模型行(属性.get('model'),输入字段),
        位置=属性.get('position'),
        禁用=属性.get('disabled') is True,
        展开=属性.get('expanded') is True,
        输入字段=输入字段,
        输入回退=输入回退,
        输入载入中=属性.get('inputLoading') is True,
        推理档位=tuple(推理档位),
        上下文窗口值=上下文值,
        上下文窗口占位=上下文占位,
        上下文窗口变更=上下文变更,
        最大输出值=最大输出值,
        最大输出占位=最大输出占位,
        最大输出变更=最大输出变更,
        字段变更=属性['onFieldChange'],
        标识落定=属性.get('onIdBlur'),
        输入变更=属性['onInputChange'],
        推理变更=属性['onReasoningChange'],
        展开切换=属性['onToggle'],
        删除=属性['onRemove'],
    )


class 展开钮(button):
    '展开或收起这一行的选项'
    def __init__(自身,规格):
        子=[图标('chevron-down-14' if 规格.展开 else 'chevron-right-14',{})]
        super().__init__({
            'type':'button',
            'class':'iconButton',
            'data-dsh-css':样式模块,
            'aria-label':'模型选项'+' '+str(规格.位置),
            'aria-expanded':'true' if 规格.展开 else 'false',
            'title':'模型选项',
            '被点击时':规格.展开切换,
        },*子)


class 删除钮(button):
    '删掉这一行'
    def __init__(自身,规格):
        属性={
            'type':'button',
            'class':'iconButton iconButtonDanger',
            'data-dsh-css':样式模块,
            'aria-label':'删除模型'+' '+str(规格.位置),
            'title':'删除模型',
            '被点击时':规格.删除,
        }
        if 规格.禁用 is True:
            属性['disabled']=True
        super().__init__(属性,图标('trash-16',{'size':14}))


class 模型行(div):
    '一行模型。展开区按这一轮的开合长在同一个根里'
    def __init__(自身,属性):
        规格=读模型表行规格(属性)
        模型=规格.模型
        行子=[
            文本框(规格,'id','模型 ID',模型.标识),
            文本框(规格,'name','显示名称',模型.名称),
            展开钮(规格),
            删除钮(规格),
        ]
        子节点=[div({'class':'modelRow','data-dsh-css':样式模块},*行子)]
        #展开时才把窗口、输出上限、输入类型和推理挂上
        if 规格.展开 is True:
            区子=[
                容量框(规格,'contextWindow','上下文窗口',
                    规格.上下文窗口值,规格.上下文窗口占位),
                容量框(规格,'maxTokens','最大输出 token 数',
                    规格.最大输出值,规格.最大输出占位),
                输入类型({
                    'model':属性.get('model'),
                    'field':规格.输入字段,
                    'fallback':规格.输入回退,
                    'position':规格.位置,
                    'disabled':规格.禁用 or 规格.输入载入中,
                    'onChange':规格.输入变更,
                }),
            ]
            if len(规格.推理档位)>0:
                区子.append(推理区({
                    '条目':模型.推理条目,
                    'levels':规格.推理档位,
                    'position':规格.位置,
                    'disabled':规格.禁用,
                    'onChange':规格.推理变更,
                }))
            子节点.append(div({'class':'modelAdvanced','data-dsh-css':样式模块},*区子))
        super().__init__({'class':'modelEntry','data-dsh-css':样式模块},*子节点)


class 文本框(input):
    '标识或显示名的输入框。提交时才写回，键入中途不换节点'
    def __init__(自身,规格,字段,标签,取值):
        def 字段变更(事件):
            '名称清空就从档案拿掉；标识保留空串'
            提交值=事件.target.value
            if 字段=='name' and 提交值=='':
                规格.字段变更(字段,None)
                return
            规格.字段变更(字段,提交值)

        框属性={
            'class':'input',
            'data-dsh-css':样式模块,
            'type':'text',
            'value':取值 if type(取值) is str else '',
            'placeholder':标签,
            'aria-label':标签+' '+str(规格.位置),
            '已变更时':字段变更,
        }
        if 规格.禁用 is True:
            框属性['disabled']=True
        if 字段=='id' and 规格.标识落定 is not None:
            框属性['失焦时']=规格.标识落定
        super().__init__(框属性)


class 容量框(label):
    '容量输入框。根是带标题的 label，值不是字符串时写空'
    def __init__(自身,规格,字段,标签,取值,占位):
        def 容量变更(事件):
            '容量提交时交给这一行对应的回调'
            回调=规格.上下文窗口变更
            if 字段=='maxTokens':
                回调=规格.最大输出变更
            if 回调 is not None:
                回调(事件.target.value)

        框属性={
            'class':'input',
            'data-dsh-css':样式模块,
            'type':'text',
            'inputmode':'numeric',
            'value':'' if 取值 is None else str(取值),
            'placeholder':'' if 占位 is None else str(占位),
            'aria-label':标签+' '+str(规格.位置),
            '已变更时':容量变更,
        }
        if 规格.禁用 is True:
            框属性['disabled']=True
        super().__init__(
            {'class':'modelField','data-dsh-css':样式模块},
            span({'class':'modelFieldLabel','data-dsh-css':样式模块},标签),
            input(框属性),
        )
