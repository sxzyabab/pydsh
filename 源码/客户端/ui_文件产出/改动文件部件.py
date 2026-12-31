'''改动卡的部件：抬头、行与悬停预览的形状、计数与按钮。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span,text
lazy from ..ui_基础界面组件 import 文件类型字形
lazy from ..ui_基础界面组件 import 摆位规格
lazy from .改动 import 改动对比网址
lazy from .产出文件 import 产出文件
lazy from .样式_改动文件 import 样式模块,所有样式 as 改动文件样式表
lazy from .样式_产出文件 import 所有样式 as 对比样式表

__all__=[
    '所有样式','对比样式模块','抬头规格','行规格','预览规格',
    '读抬头规格','读行规格','读预览规格','分组','改动计数','计数值',
    '改动抬头','改动行','改动文件预览',
]

所有样式=(*改动文件样式表,*对比样式表)

对比样式模块='FileDiff'


@数据类(frozen=True)
class 抬头规格:
    '''改动卡抬头。
    图标路径与图标类别二选一，路径优先；
    二进制与过大只有真才算，二者都为真时按二进制显示；
    描述标识缺席时不写 aria-describedby。'''
    图标路径:str|None
    图标类别:str|None
    题文:str
    增加:int
    删除:int
    二进制:bool
    过大:bool
    无障碍:str
    描述标识:str|None
    点下:object


@数据类(frozen=True)
class 行规格:
    '改动列表里的一行，描述标识把它和隐藏的完整路径连起来'
    展示名:str
    增加:int
    删除:int
    二进制:bool
    过大:bool
    描述标识:str
    点下:object


@数据类(frozen=True)
class 预览规格:
    '''一份悬停预览的只读形状。
    会话标识与序号都可能缺席，缺席时没有对比地址；
    显示是展开成宿主拼写后的路径。'''
    会话标识:object
    序号:int|None
    下标:int
    显示:str


def 读抬头规格(属性:dict)->抬头规格:
    '读改动卡抬头，缺席的键按文档里的缺省语义'
    图标路径=属性.get('图标路径')
    图标类别=属性.get('图标类别')
    描述标识=属性.get('描述标识')
    无障碍=属性.get('无障碍')
    return 抬头规格(
        图标路径=图标路径 if type(图标路径) is str else None,
        图标类别=图标类别 if type(图标类别) is str else None,
        题文=str(属性.get('题文','')),
        增加=属性.get('增加',0),
        删除=属性.get('删除',0),
        二进制=属性.get('二进制') is True,
        过大=属性.get('过大') is True,
        无障碍='' if 无障碍 is None else str(无障碍),
        描述标识=描述标识 if type(描述标识) is str else None,
        点下=属性.get('点下'),
    )


def 读行规格(属性:dict)->行规格:
    '读改动列表里的一行'
    描述标识=属性.get('描述标识')
    return 行规格(
        展示名=str(属性.get('展示名','')),
        增加=属性.get('增加',0),
        删除=属性.get('删除',0),
        二进制=属性.get('二进制') is True,
        过大=属性.get('过大') is True,
        描述标识='' if 描述标识 is None else str(描述标识),
        点下=属性.get('点下'),
    )


def 读预览规格(属性:dict)->预览规格:
    '读一份悬停预览'
    序号=属性.get('序号')
    下标=属性.get('下标')
    return 预览规格(
        会话标识=属性.get('会话标识'),
        序号=序号 if type(序号) is int else None,
        下标=下标 if type(下标) is int else 0,
        显示=str(属性.get('显示','')),
    )


def 分组(数:object)->str:
    '按 en-US 给行数加千分位'
    return format(int(数),',')


################################ 计数 ################################

class 改动计数(span):
    '两个相邻的数字，增减各一颗'

    def __init__(自身,增加:int,删除:int):
        super().__init__({},
            span({'data-dsh-css':样式模块,'class':'added'},'+'+str(分组(增加))),
            span({'data-dsh-css':样式模块,'class':'deleted'},'-'+str(分组(删除))),
        )


class 计数值(span):
    '二进制、过大，或增减行数'

    def __init__(自身,二进制:bool,过大:bool,增加:int,删除:int):
        if 二进制 is True:
            super().__init__({'data-dsh-css':样式模块,'class':'statCounts'},
                text('二进制'))
            return
        if 过大 is True:
            super().__init__({'data-dsh-css':样式模块,'class':'statCounts'},
                text('过大'))
            return
        super().__init__({'data-dsh-css':样式模块,'class':'statCounts'},
            *改动计数(增加,删除).子节点)


################################ 抬头与行 ################################

class 改动抬头(button):
    '抬头按钮。图标、标题与计数，悬停时换成预览提示'

    def __init__(自身,规格:抬头规格,锚名:str):
        if 规格.图标路径 is not None:
            图标=文件类型字形(路径=规格.图标路径,尺寸=20)
        else:
            图标=文件类型字形(类别=规格.图标类别,尺寸=20)
        属性={
            'data-dsh-css':样式模块,
            'class':'header',
            'type':'button',
            'aria-label':规格.无障碍,
            '被点击时':规格.点下,
        }
        if 规格.描述标识 is not None:
            属性['aria-describedby']=规格.描述标识
        super().__init__(属性,
            span({'data-dsh-css':样式模块,'class':'tile'},图标),
            span({'data-dsh-css':样式模块,'class':'titles'},
                span({'data-dsh-css':样式模块,'class':'title'},规格.题文),
                span({'data-dsh-css':样式模块,'class':'stat'},
                    计数值(规格.二进制,规格.过大,规格.增加,规格.删除),
                    span({'data-dsh-css':样式模块,'class':'previewHint'},
                        '在侧边栏预览'))),
            样式={'anchor-name':锚名})


class 改动行(button):
    '改动列表里的一行按钮。路径与计数'

    def __init__(自身,规格:行规格,锚名:str):
        属性={
            'data-dsh-css':样式模块,
            'class':'row',
            'type':'button',
            'aria-label':'查看 '+规格.展示名+' 的改动',
            '被点击时':规格.点下,
        }
        if 规格.描述标识!='':
            属性['aria-describedby']=规格.描述标识
        super().__init__(属性,
            span({'data-dsh-css':样式模块,'class':'path'},规格.展示名),
            span({'data-dsh-css':样式模块,'class':'counts'},
                计数值(规格.二进制,规格.过大,规格.增加,规格.删除)),
            样式={'anchor-name':锚名})


################################ 悬停预览 ################################

class 改动文件预览(div):
    '''悬停卡里的路径与对比正文。
    锚名取自行按钮，位置由 CSS 锚点算，卡片留在改动卡的描述树里。'''

    def __init__(自身,规格:预览规格,对比:object,重试:object,锚名:str):
        正文=产出文件({
            'state':读对比态(规格.会话标识,规格.序号,规格.下标,对比),
            'split':False,
            'wrap':False,
            'retry':重试,
        })
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'preview',
            'data-changes-hover-preview':'',
        },div({'data-dsh-css':对比样式模块,'class':'root'},
            div({'data-dsh-css':对比样式模块,'class':'header'},
                span({'data-dsh-css':样式模块,'class':'previewPath',
                    'data-changes-preview-path':''},规格.显示)),
            正文),
            样式=摆位规格(锚点侧='bottom',对齐='start',间隙=4).定位样式(锚名))


def 读对比态(会话标识:object,序号:int|None,下标:int,对比:object)->object|None:
    '这一份对比，坐标缺席或还没读过时是 None'
    if 会话标识 is None or 序号 is None:
        return None
    网址=改动对比网址(会话标识,序号,下标)
    return 对比.读快照().按址.get(网址)
