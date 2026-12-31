'停靠套件内部共用：刷新事件、类名、字形、说明泡与意图调用。类名与数据属性保持上游英文'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import span
lazy from ...ui_基础界面组件 import 摆位规格
lazy from ...ui_基础界面组件 import path,svg
lazy from ...ui_基础界面组件 import 快捷键组
lazy from .样式_停靠套件 import 样式模块,所有样式
if 仅类型检查:
    from pywebbridge import 元素

__all__=['停靠变了','类名','图形','路径','提示球','样式模块','所有样式','调意图','始终']

停靠变了='sidebar-right/changed'
#布局状态的所有者广播这个名字，本包份额里的 state 就是它的快照。这里只写字符串不导入：
#那个包依赖本包，反过来导入会成环


def 类名(*段:object)->str:
    '把要挂上的类名拼成一段。空的段丢掉'
    出=[]
    for 段名 in 段:
        if 段名:
            出.append(段名)
    return ' '.join(出)


def 图形(子:object|None=None)->元素:
    '16 像素的 svg 描述。子节点是 path'
    if 子 is None:
        孩子=()
    elif isinstance(子,(list,tuple)):
        孩子=子
    else:
        孩子=(子,)
    return svg({
        'width':'16',
        'height':'16',
        'viewBox':'0 0 16 16',
        'fill':'none',
        'aria-hidden':'true',
    },*孩子)


def 路径(数据:str,填充:str|None=None)->元素:
    '一条 path。没给填充就用描边'
    属性={'d':数据}
    if 填充 is None:
        属性['stroke']='currentColor'
    else:
        属性['fill']=填充
    return path(属性)


class 提示球(span):
    '挂在锚上的说明。位置交给 CSS 锚点，显隐交给样式表里的悬停规则'
    def __init__(自身,锚名:str,文:str,键列:list|tuple|None=None):
        '说明文字与可选的键帽列，摆位落在锚点下方'
        子=[span({'class':'dockTipLabel','data-dsh-css':样式模块},文)]
        if 键列:
            子.append(快捷键组(list(键列),'tooltip'))
        super().__init__({'class':'dockTip','data-dsh-css':样式模块,'role':'tooltip'},*子,
            样式=摆位规格(锚点侧='bottom',间隙=4,边距=12).定位样式(锚名))


def 调意图(意图:object,名:str,*参数:object)->object:
    '调用嵌入方意图。意图可以是带方法的对象，也可以是同名键的 dict'
    if isinstance(意图,dict):
        return 意图[名](*参数)
    return getattr(意图,名)(*参数)


def 始终(标识:str|None=None)->bool:
    '缺省策略：每个窗格都能加，每个标签都能关'
    return True
