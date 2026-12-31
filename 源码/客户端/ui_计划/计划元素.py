'本包用到的自定义元素。把重复出现的结构写成描述类，调用处只传内容'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,span
lazy from pywebbridge.元素.SVG import svg
lazy from ..ui_基础界面组件 import 描边图标工具,常规描边#计划字形
lazy from ..ui_基础界面组件 import path
lazy from ..ui_基础界面组件 import 材料图标#文件类型图标
lazy from .计划 import 已提交计划

__all__=['计划文件图标','计划卡按钮','计划开关按钮','查看全文按钮']

右折箭头=['M6 12L9.29289 8.70711C9.68342 8.31658 9.68342 7.68342 9.29289 7.29289L6 4']#查看全文那个箭头
悬停叉形='M15 8A7 7 0 1 1 1 8A7 7 0 1 1 15 8ZM6.409 10.652L5.348 9.591L6.939 8L5.348 6.409L6.409 5.348L8 6.939L9.591 5.348L10.652 6.409L9.061 8L10.652 9.591L9.591 10.652L8 9.061Z'#悬停时换成关闭叉
计划文档字形=(
    {'d':'M4.9375 5.90295H11.0625','stroke':'currentColor'},
    {'d':'M4.9375 9.02991H8.27841','stroke':'currentColor'},
    {'d':'M12.5 1.32617C13.3039 1.32617 14 1.95171 14 2.77637V7.61328L13 8.68164V2.77637C13 2.55186 12.8007 2.32617 12.5 2.32617H3.5C3.1993 2.32617 3 2.55186 3 2.77637V13.2246C3.00044 13.4489 3.19963 13.6738 3.5 13.6738H8.32812L7.39258 14.6738H3.5C2.69637 14.6738 2.00042 14.0489 2 13.2246V2.77637C2 1.95171 2.69613 1.32617 3.5 1.32617H12.5Z','fill':'currentColor'},
    {'d':'M8.97212 14.3693C9.17511 14.5723 9.37811 14.7753 9.5811 14.9783C9.67012 14.8953 9.75914 14.8123 9.84815 14.7293C11.4505 13.2352 13.0528 11.7411 14.6551 10.247C14.7441 10.164 14.8331 10.081 14.9221 9.99803C14.5989 9.6748 14.2756 9.35157 13.9524 9.02834C13.8694 9.11736 13.7864 9.20637 13.7034 9.29539C12.2093 10.8977 10.7152 12.5 9.22113 14.1023C9.13813 14.1913 9.05513 14.2803 8.97212 14.3693Z','fill':'currentColor'},
    {'d':'M11.6323 13.7841C11.6323 14.0395 11.6323 14.295 11.6323 14.5504C11.6812 14.5523 11.7301 14.5543 11.779 14.5562C12.659 14.5913 13.539 14.6262 14.419 14.6614C14.4679 14.6633 14.5168 14.6653 14.5657 14.6672C14.5657 14.3339 14.5657 14.0006 14.5657 13.6672C14.5168 13.6692 14.4679 13.6711 14.419 13.6731C13.539 13.7081 12.659 13.7432 11.779 13.7783C11.7301 13.7802 11.6812 13.7821 11.6323 13.7841Z','fill':'currentColor'},
)#静止态的计划文档字形


class 计划文件图标(svg):
    '计划文档的图标。字形走 Material 名对照，画出的是 svg 本身'

    def __init__(自身,字号:int=20,附加类:str|None=None,字形名:str='notes',样式:str|None=None):
        '字号是图标边长。附加类加额外类名。样式是本页模块名，用于命中模块里的规则'
        图=材料图标(字形名,字号,附加类,样式)
        图属性=dict(图.属性)
        图属性['aria-hidden']='true'
        super().__init__(图属性,*图.子节点)


class 计划卡按钮(button):
    '一张计划卡：图标、标题、说明和打开字样。内容全由调用方给出'

    def __init__(自身,计划:已提交计划,读屏标签:str,样式:str,点击:可调用|None=None):
        '计划是已提交计划，读屏标签给屏幕阅读器念，样式是本页的样式模块名。点击回调随建树一次挂好'
        属性={
            'type':'button',
            'class':'card',
            'data-dsh-css':样式,
            'aria-label':读屏标签,
        }
        if 点击 is not None:#回调写进属性，桥在建树同一次 RPC 里挂上监听
            属性['被点击时']=点击
        super().__init__(属性,
            span({'class':'cardIcon','data-dsh-css':样式},计划文件图标()),
            span({'class':'cardDetails','data-dsh-css':样式},
                span({'class':'cardTitle','data-dsh-css':样式},计划.文档.标题),
                span({'class':'cardDescription','data-dsh-css':样式},'计划 · Markdown'),
            ),
            span({'class':'cardOpen','data-dsh-css':样式},'打开'),
        )


class 计划开关按钮(button):
    '计划模式开关的按钮。平常显示计划文档，悬停换成关闭叉'

    def __init__(自身,样式:str,不可点:bool=False,点击:可调用|None=None):
        '样式是本页的样式模块名，不可点时禁用。点击回调随建树一次挂好'
        #两个字形都要带模块属性，样式表里 .restGlyph 与 .hoverGlyph 的规则才命得中
        静止字形=[]
        for 路径属性 in 计划文档字形:
            静止字形.append(path(路径属性))
        静止图标=svg({
            'width':'14',
            'height':'14',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'xmlns':'http://www.w3.org/2000/svg',
            'aria-hidden':'true',
            'stroke-width':str(常规描边),
            'class':'restGlyph',
            'data-dsh-css':样式,
        },*静止字形)
        悬停图标=svg({
            'width':'14',
            'height':'14',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'xmlns':'http://www.w3.org/2000/svg',
            'aria-hidden':'true',
            'stroke-width':str(常规描边),
            'class':'hoverGlyph',
            'data-dsh-css':样式,
        },
            path({'fill-rule':'evenodd','clip-rule':'evenodd','d':悬停叉形,'fill':'currentColor'}),
        )
        按钮属性={
            'type':'button',
            'class':'chip',
            'data-dsh-css':样式,
            'aria-label':'计划模式已开启，按下关闭',
            'title':'计划模式已开启 — 点击关闭（/plan off）',
        }
        if 不可点:
            按钮属性['disabled']=True
        if 点击 is not None:#回调写进属性，桥在建树同一次 RPC 里挂上监听
            按钮属性['被点击时']=点击
        super().__init__(
            按钮属性,
            span({'class':'glyph','data-dsh-css':样式,'aria-hidden':'true'},静止图标,悬停图标),
            '计划',
        )


class 查看全文按钮(button):
    '待审计划那个「查看全文」的按钮，图标加文字'

    def __init__(自身,样式:str,点击:可调用|None=None):
        '样式是本页的样式模块名。点击回调随建树一次挂好'
        属性={
            'type':'button',
            'class':'reviewLink',
            'data-dsh-css':样式,
            'title':'在侧边栏打开计划',
            'aria-label':'在侧边栏打开计划',
        }
        if 点击 is not None:#回调写进属性，桥在建树同一次 RPC 里挂上监听
            属性['被点击时']=点击
        super().__init__(属性,
            描边图标工具.描边图标({'size':14},'0 0 16 16',右折箭头,14,常规描边),
            '查看全文',
        )
