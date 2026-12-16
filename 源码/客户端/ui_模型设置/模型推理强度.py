'手写路由上一行模型的推理档位：开关，然后每个档位一行'
from dataclasses import dataclass
from collections.abc import Callable as 可调用
from pywebbridge.元素 import button,div,input,option,p,select,span
from ..ui_基础界面组件 import 图标
from ..ui_基础界面组件 import 开关标记
from .编辑器页脚 import 样式模块

__all__=[
    '校验推理强度','读推理条目','模型推理强度规格','读模型推理强度规格',
    '推理区',
]

初始档位=('off','low','medium','high')


def 默认值(档):
    'Off 不发送值。其余档位默认就把档位名发给接口'
    if 档=='off':
        return None
    return 档


def 接受值(档,线):
    '非空字符串可以。Off 也可以不带值'
    if type(线) is str:
        return len(线)>0
    return 线 is None and 档=='off'


def 读推理条目(模型):
    '按存下来的顺序读档位。字段不在或为 false 时没有这份声明'
    if type(模型) is not dict:
        return None
    if 'reasoningEfforts' not in 模型:
        return None
    值=模型['reasoningEfforts']
    if 值 is None:
        return ()
    if type(值) is not dict:
        return None
    return tuple(值.items())


def 校验推理强度(取值):
    '手写路由的推理档位。第一行不合法就返回行号和说明'
    from .DeepSeek模型编辑器 import 模型草稿表
    序号=0
    for 模型 in 模型草稿表(取值):
        条目=读推理条目(模型)
        if 条目 is not None:
            非法=False
            for 档,线 in 条目:
                if 接受值(档,线) is False:
                    非法=True
                    break
            if 非法:
                return {
                    'index':序号,
                    'key':'关闭以外的档位都需要填写 API 参数值，且参数值不能为空字符串。',
                }
            有思考=False
            for 档,线 in 条目:
                if 档!='off':
                    有思考=True
                    break
            if 有思考 is False:
                return {
                    'index':序号,
                    'key':'至少添加一个关闭以外的档位；不需要思考请关闭推理等级。',
                }
        序号=序号+1
    return None


@dataclass(frozen=True)
class 模型推理强度规格:
    '''一行推理档位的只读形状。
    levels 是 schema 允许的档位；
    efforts 为 None 表示没有这份声明，空元组表示开着但一档都没有；
    disabled 缺席时不禁用；
    position 缺席时无障碍名不带序号；
    onChange 必需，收到 None 或新的 (档, 值) 元组。'''
    档位:tuple=()
    条目:object=None
    禁用:bool=False
    位置:object=None
    变更:可调用=None


def 读模型推理强度规格(属性):
    '外部份额只在这里读一次，缺席语义见 模型推理强度规格'
    if type(属性) is not dict:
        raise TypeError('模型推理强度份额必须是 dict')
    档位=属性.get('levels',())
    if type(档位) is not list and type(档位) is not tuple:
        档位=()
    条目=None
    if '条目' in 属性:
        直接=属性['条目']
        if 直接 is None:
            条目=None
        elif type(直接) is list or type(直接) is tuple:
            条目=tuple(直接)
    else:
        条目=读推理条目(属性.get('model'))
    if 属性.get('onChange') is None:
        raise ValueError('模型推理强度份额缺少 onChange')
    return 模型推理强度规格(
        档位=tuple(档位),
        条目=条目,
        禁用=属性.get('disabled') is True,
        位置=属性.get('position'),
        变更=属性['onChange'],
    )


class 推理区(div):
    '开关、档位行与添加钮，整组一棵。所有键入都等提交才写回，键入中途不换节点'

    def __init__(自身,属性):
        规格=读模型推理强度规格(属性)
        标题='推理等级'
        if 规格.位置 != None:
            标题=标题+' '+str(规格.位置)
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
                变更=计算切换回调(规格),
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

    def 档位区子节点(自身,规格):
        '已声明时的表头、各行、错误与添加钮'
        子节点=[]
        已用=[]
        for 档,线 in 规格.条目:
            已用.append(档)
        if len(规格.条目)>0:
            子节点.append(div(
                {'class':'modelReasoningRow','data-dsh-css':样式模块,
                 'aria-hidden':'true'},
                span({'class':'modelFieldLabel','data-dsh-css':样式模块},
                    '档位'),
                span({'class':'modelFieldLabel','data-dsh-css':样式模块},
                    'API 参数值'),
            ))
        序号=0
        for 档,线 in 规格.条目:
            子节点.append(档位行(规格,档,线,序号,已用))
            序号=序号+1
        拒绝=False
        for 档,线 in 规格.条目:
            if 接受值(档,线) is False:
                拒绝=True
                break
        缺档=True
        for 档 in 已用:
            if 档!='off':
                缺档=False
                break
        if 拒绝:
            子节点.append(p({'class':'error','data-dsh-css':样式模块},
                '关闭以外的档位都需要填写 API 参数值，且参数值不能为空字符串。'))
        elif 缺档:
            子节点.append(p({'class':'error','data-dsh-css':样式模块},
                '至少添加一个关闭以外的档位；不需要思考请关闭推理等级。'))
        #档位用尽或整表禁用时，添加钮不可按
        满了=True
        for 档 in 规格.档位:
            if 档 not in 已用:
                满了=False
                break
        加属性={
            'type':'button',
            'class':'addModelButton',
            'data-dsh-css':样式模块,
            '被点击时':计算加档回调(规格,已用),
        }
        if 规格.禁用 is True or 满了 is True:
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

    def __init__(自身,规格,档,线,序号,已用):
        #已占用的档位不再给别的行。off 的参数值锁死
        可选=[]
        if 档 not in 规格.档位:
            可选.append(档)
        for 候选 in 规格.档位:
            if 候选==档 or 候选 not in 已用:
                可选.append(候选)
        项列=[]
        for 候选 in 可选:
            项列.append(option({'value':候选},候选))
        选属性={
            'class':'input selectInput',
            'data-dsh-css':样式模块,
            'value':档,
            'aria-label':'档位'+' '+str(序号+1),
            '已变更时':计算换档回调(规格,序号,档,线),
        }
        if 规格.禁用 is True:
            选属性['disabled']=True
        框属性={
            'class':'input modelReasoningValueInput',
            'data-dsh-css':样式模块,
            'type':'text',
            'value':'' if type(线) is not str else 线,
            'placeholder':'关闭思考' if 档=='off' else 档,
            'aria-label':档+' '+'API 参数值',
            '已变更时':计算落值回调(规格,序号,档,线),
        }
        if 接受值(档,线) is False:
            框属性['aria-invalid']='true'
        if 规格.禁用 is True or 档=='off':
            框属性['disabled']=True
        删属性={
            'type':'button',
            'class':'iconButton iconButtonDanger',
            'data-dsh-css':样式模块,
            'aria-label':'删除档位'+' '+档,
            'title':'删除档位',
            '被点击时':计算删行回调(规格,序号),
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


def 换项(条目,序号,新项):
    '替换第几项，其余原样'
    下一=[]
    下标=0
    for 项 in 条目:
        if 下标==序号:
            下一.append(新项)
        else:
            下一.append(项)
        下标=下标+1
    return tuple(下一)


def 计算切换回调(规格):
    '打开时放上 Off 和常见三档里 schema 有的那些'
    def 切换(开):
        '收到开关态'
        if 开 is True:
            初始=[]
            for 档 in 初始档位:
                if 档 in 规格.档位:
                    初始.append((档,默认值(档)))
            规格.变更(tuple(初始))
            return
        规格.变更(None)
    return 切换


def 计算换档回调(规格,序号,档,线):
    '换档时两个思考档之间的自定义拼写带着走，经过 Off 就重置'
    def 换档(事件):
        '收到新的档位'
        到=事件.target.value
        带走=(
            type(线) is str and len(线)>0 and 线!=档
            and 档!='off' and 到!='off'
        )
        规格.变更(换项(规格.条目,序号,(到,线 if 带走 else 默认值(到))))
    return 换档


def 计算落值回调(规格,序号,档,线):
    '提交时落定。空的按这一档的默认值'
    def 落值(事件):
        '收到这一格的提交'
        修剪=事件.target.value.strip()
        存=默认值(档) if len(修剪)==0 else 修剪
        if 存==线:
            return
        规格.变更(换项(规格.条目,序号,(档,存)))
    return 落值


def 计算删行回调(规格,序号):
    '去掉这一档'
    def 删行(事件):
        '点删除'
        下一=[]
        下标=0
        for 项 in 规格.条目:
            if 下标!=序号:
                下一.append(项)
            下标=下标+1
        规格.变更(tuple(下一))
    return 删行


def 计算加档回调(规格,已用):
    '优先加上比现有更高的下一档'
    def 加档(事件):
        '点添加档位'
        最高=-1
        for 档 in 已用:
            下标=-1
            if 档 in 规格.档位:
                下标=规格.档位.index(档)
            if 下标>最高:
                最高=下标
        选中=None
        下标=0
        for 候选 in 规格.档位:
            if 下标>最高 and 候选 not in 已用:
                选中=候选
                break
            下标=下标+1
        if 选中 is None:
            for 候选 in 规格.档位:
                if 候选 not in 已用:
                    选中=候选
                    break
        if 选中 is None:
            return
        下一=list(规格.条目)
        下一.append((选中,默认值(选中)))
        规格.变更(tuple(下一))
    return 加档
