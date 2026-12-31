'回合尾悬停预览和侧栏审阅共用的文件对比'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,元素,p,section,span
lazy from .改动 import 读改动对比,对比块
lazy from .样式_产出文件 import 样式模块,所有样式

__all__=[
    '最大绘制行数','块行','分栏行','计算绘制块','产出状态','对比注记',
    '统一差异行','分栏行节点','产出文件',
    '样式模块','所有样式',
]

最大绘制行数=5000


class 产出状态(p):
    '产出内容不可用时的说明。需要读屏播报时给角色'
    def __init__(自身,*子:object,角色:str|None=None):
        属性={'data-dsh-css':样式模块,'class':'status'}
        if 角色 is not None:
            属性['role']=角色
        super().__init__(属性,*子)


class 对比注记(p):
    '对比区顶上的一句注记。标记是这一句的诊断属性'
    def __init__(自身,文本:str,标记:dict):
        属性={'data-dsh-css':样式模块,'class':'note'}
        属性.update(标记)
        super().__init__(属性,文本)


class 行号格(span):
    '差异行左侧的行号格。旧号与新号各一格'
    def __init__(自身,号:int|None):
        super().__init__({'data-dsh-css':样式模块,'class':'number'},
            '' if 号 is None else str(号))


class 差异记号格(span):
    '差异行中间那一格：加号、减号或空格'
    def __init__(自身,记号:str):
        super().__init__({'data-dsh-css':样式模块,'class':'sign'},记号)


class 差异块(section):
    '统一差异的一个块：块头加这一块的行'
    def __init__(自身,块头文:str,*行节点:object):
        super().__init__({'data-dsh-css':样式模块,'class':'hunk'},
            div({
                'data-dsh-css':样式模块,
                'class':'hunkHeader',
                'data-diff-hunk-header':'',
            },块头文),
            *行节点,
        )


class 统一差异行(div):
    '统一差异的一行：两个行号、记号与文本'
    def __init__(自身,种类:str,旧号:int|None,新号:int|None,文本:str):
        '种类决定类名与记号'
        if 种类=='add':
            记号文='+'
        elif 种类=='del':
            记号文='-'
        else:
            记号文=' '
        super().__init__({
            'data-dsh-css':样式模块,
            'class':['line',种类],
            'data-diff-line':种类,
        },行号格(旧号),行号格(新号),
            差异记号格(记号文),
            span({'data-dsh-css':样式模块,'class':'text'},文本))


class 分栏行节点(div):
    '分栏里的一行：列式只画一侧，逐行画左右两格'
    def __init__(自身,行节点:分栏配对行,列式:bool,侧:str|None=None):
        '列式只取说明的那侧，逐行两侧各一格'
        两侧=[]
        for 侧名 in ('left','right'):
            两侧.append(行节点.左分栏格子 if 侧名=='left' else 行节点.右分栏格子)
        if 列式:
            格=两侧[0]
            if 侧=='right':
                格=两侧[1]
            种类='empty' if 格 is None else 格.种类
            super().__init__({
                'data-dsh-css':样式模块,
                'class':['sideLine',种类],
                'data-diff-line':分栏行种类(行节点),
            },行号格(None if 格 is None else 格.行号),
                span({'data-dsh-css':样式模块,'class':'text'},
                    '' if 格 is None else 格.文本))
            return
        格节点=[]
        for 格 in 两侧:
            种类='empty' if 格 is None else 格.种类
            格节点.append(span({
                'data-dsh-css':样式模块,
                'class':['cell',种类],
            },行号格(None if 格 is None else 格.行号),
                span({'data-dsh-css':样式模块,'class':'text'},
                    '' if 格 is None else 格.文本)))
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'splitLine',
            'data-diff-line':分栏行种类(行节点),
        },*格节点)


@数据类(frozen=True)
class 分栏块:
    '一侧的一段，表头是统一差异的块头文本'
    表头:str
    行表:tuple


@数据类(frozen=True)
class 差异行条目:
    '统一差异的一行，旧号或新号缺席时为 None'
    种类:str
    旧号:int|None
    新号:int|None
    文本:str


@数据类(frozen=True)
class 分栏格子:
    '分栏里的一格，行号是这一侧的，空侧没有'
    种类:str
    行号:int|None
    文本:str


@数据类(frozen=True)
class 分栏配对行:
    '左右两栏的一行，左分栏格子或右分栏格子为空时那一格留白'
    左分栏格子:分栏格子|None
    右分栏格子:分栏格子|None


@数据类(frozen=True)
class 绘制结果:
    '要画的块与是否截断'
    块表:tuple
    截断:bool


@数据类(frozen=True)
class 产出文件规格:
    '''对比区这一轮要画什么。
    种类是 读取中、缺失、失败、二进制、过大 或 对比，
    只有 对比 时 对比 不为 None，
    分栏 只有在既有新增又有删除时才可能为真，
    重试 缺席时失败提示没有回调。'''
    种类:str
    对比:object
    分栏:bool
    换行:bool
    重试:object


def 读产出文件规格(属性:object)->产出文件规格:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    state 缺席或为 loading 时按读取中，missing 是缺失，error 是失败，
    其余必须是能读成改动对比的记录，读不出来按失败。
    split 只有为真且对比里既有新增又有删除时才算左右，
    wrap 只有为真才算，retry 缺席或为 None 时失败提示没有回调。'''
    if type(属性) is not dict:
        raise TypeError('产出文件的份额必须是 dict')
    状态=属性.get('state')
    种类='读取中'
    对比=None
    if 状态 is None or 状态=='loading':
        种类='读取中'
    elif 状态=='missing':
        种类='缺失'
    elif type(状态) is dict:
        对比=读改动对比(状态)
        if 对比 is None:
            种类='失败'
        elif 对比.种类=='binary':
            种类='二进制'
        elif 对比.种类=='oversized':
            种类='过大'
        else:
            种类='对比'
    else:
        种类='失败'
    #只有一侧有变化时左右对比没有意义，强制回单栏
    分栏=False
    if 种类=='对比' and 属性.get('split') is True:
        有增=False
        有删=False
        for 块 in 对比.块表:
            for 行 in 块.行表:
                if 行.记号=='+':
                    有增=True
                elif 行.记号=='-':
                    有删=True
            if 有增 and 有删:
                break
        分栏=有增!=有删
    换行=属性.get('wrap') is True
    重试=属性.get('retry')
    return 产出文件规格(
        种类=种类,对比=对比,分栏=分栏,换行=换行,重试=重试)


def 块行(块:对比块)->tuple:
    '上下文两边计数，删除只计旧侧，新增只计新侧'
    旧号=块.旧起
    新号=块.新起
    行表=[]
    for 行 in 块.行表:
        if 行.记号=='+':
            行表.append(差异行条目(种类='add',旧号=None,新号=新号,文本=行.文本))
            新号+=1
        elif 行.记号=='-':
            行表.append(差异行条目(种类='del',旧号=旧号,新号=None,文本=行.文本))
            旧号+=1
        else:
            行表.append(差异行条目(种类='context',旧号=旧号,新号=新号,文本=行.文本))
            旧号+=1
            新号+=1
    return tuple(行表)


def 分栏行(块:对比块)->tuple:
    '一段删除和紧跟的新增按行对齐，上下文两边都有'
    行表=[]
    删除=[]
    新增=[]

    def 冲掉():
        '把攒下的删除和新增按行配对'
        长度=len(删除) if len(删除)>len(新增) else len(新增)
        下标=0
        while 下标<长度:
            左=删除[下标] if 下标<len(删除) else None
            右=新增[下标] if 下标<len(新增) else None
            行表.append(分栏配对行(左分栏格子=左,右分栏格子=右))
            下标+=1
        删除.clear()
        新增.clear()

    for 行 in 块行(块):
        if 行.种类=='del':
            删除.append(分栏格子(种类='del',行号=行.旧号,文本=行.文本))
        elif 行.种类=='add':
            新增.append(分栏格子(种类='add',行号=行.新号,文本=行.文本))
        else:
            冲掉()
            行表.append(分栏配对行(
                左分栏格子=分栏格子(种类='context',行号=行.旧号,文本=行.文本),
                右分栏格子=分栏格子(种类='context',行号=行.新号,文本=行.文本)))
    冲掉()
    return tuple(行表)


def 计算绘制块(块表:tuple)->绘制结果:
    '合计超过上限时截断最后一块'
    预算=最大绘制行数
    留下=[]
    截断=False
    for 块 in 块表:
        if 预算==0:
            截断=True
            break
        if len(块.行表)<=预算:
            留下.append(块)
        else:
            截断=True
            留下.append(对比块(
                旧起=块.旧起,旧行数=块.旧行数,
                新起=块.新起,新行数=块.新行数,
                行表=块.行表[:预算],
            ))
        本次=预算 if 预算<len(块.行表) else len(块.行表)
        预算-=本次
    return 绘制结果(块表=tuple(留下),截断=截断)


def 分栏行种类(行:分栏配对行)->str:
    '任一侧是删除或新增就用那个种类，否则是上下文'
    if 行.左分栏格子 is not None and 行.左分栏格子.种类=='del':
        return 'del'
    if 行.右分栏格子 is not None and 行.右分栏格子.种类=='add':
        return 'add'
    return 'context'


def 块头(块:对比块)->str:
    '统一差异的块头'
    return ('@@ -'+str(块.旧起)+','+str(块.旧行数)
        +' +'+str(块.新起)+','+str(块.新行数)+' @@')


class 分栏列(div):
    '不换行的左右两列'

    def __init__(自身,配对:list):
        根子=[]
        for 侧 in ('left','right'):
            节表=[]
            for 块 in 配对:
                行表=[]
                for 行 in 块.行表:
                    行表.append(分栏行节点(行,True,侧))
                节表.append(差异块(块.表头,*行表))
            根子.append(div({
                'data-dsh-css':样式模块,
                'class':'column',
                'data-diff-side':侧,
            },*节表))
        super().__init__({'data-dsh-css':样式模块,'class':'columns'},*根子)


class 对比正文(div):
    '说明、截断提示和逐块的行'

    def __init__(自身,规格:产出文件规格):
        对比=规格.对比
        绘制=计算绘制块(对比.块表)
        块表=绘制.块表
        子=[]
        #没有逐行内容时给一句为什么空
        if 对比.前有 is not True:
            说明='本轮新建的文件'
        elif 对比.后有 is not True:
            说明='本轮删除的文件'
        elif len(块表)==0:
            说明='两侧内容相同'
        else:
            说明=None
        if 说明 is not None:
            记号='empty' if len(块表)==0 else 'metadata'
            子.append(对比注记(说明,{'data-diff-note':记号}))
        if 对比.逐行超时 is True:
            子.append(对比注记('逐行对比超时，按整个文件替换显示',{'data-diff-coarse':''}))
        if 绘制.截断 is True:
            子.append(对比注记('只显示前 '+str(最大绘制行数)+' 行',{'data-diff-truncated':''}))
        #不换行时左右两列各自成节，滚动同步
        if 规格.分栏 is True and 规格.换行 is not True:
            配对=[]
            for 块 in 块表:
                配对.append(分栏块(表头=块头(块),行表=分栏行(块)))
            子.append(分栏列(配对))
        else:
            for 块 in 块表:
                行节点=[]
                if 规格.分栏 is True:
                    for 行 in 分栏行(块):
                        行节点.append(分栏行节点(行,False))
                else:
                    for 行 in 块行(块):
                        行节点.append(统一差异行(
                            行.种类,行.旧号,行.新号,行.文本))
                子.append(差异块(块头(块),*行节点))
        根属性={
            'data-dsh-css':样式模块,
            'class':'body',
            'data-review-view':'split' if 规格.分栏 else 'unified',
        }
        if 规格.换行 is True:
            根属性['data-review-wrap']=''
        super().__init__(根属性,*子)


################################ 描述入口 ################################

class 产出文件(元素):
    '''对比区的一次描述。
    份额只读一次，状态决定占位还是逐块的行，
    失败时带一个重试按钮，回调缺席就不画。

    占位是段落、逐块的行是容器，两种根标签，所以走 构建。'''

    def __init__(自身,属性:dict):
        自身.规格=读产出文件规格(属性)
        super().__init__({})

    def 构建(自身)->object:
        '按状态交出对应的元素'
        规格=自身.规格
        if 规格.种类=='读取中':
            return 产出状态('正在读取改动…',角色='status')
        if 规格.种类=='缺失':
            return 产出状态('这轮改动的内容已不可用')
        if 规格.种类=='失败':
            子=[span({},'无法读取改动')]
            if 规格.重试 is not None:
                子.append(button({
                    'data-dsh-css':样式模块,
                    'class':'retry',
                    'type':'button',
                    '被点击时':计算重试回调(规格),
                },'重试'))
            return 产出状态(*子)
        if 规格.种类=='二进制':
            return 产出状态('二进制文件，无法显示改动')
        if 规格.种类=='过大':
            return 产出状态('文件过大，无法显示改动')
        return 对比正文(规格)


def 计算重试回调(规格:产出文件规格)->可调用:
    '再读这一次对比'
    def 点击_重试按钮(事件:object=None):
        '转发一次'
        重试=规格.重试
        if callable(重试):
            重试()
    return 点击_重试按钮
