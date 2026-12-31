'速查与设置行共用的规格、目录读法与渲染辅助，以及通用设置里的入口行'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,p,span
lazy from ..ui_基础界面组件 import path,svg
lazy from ..ui_基础界面组件 import 快捷键组,快捷键所有样式 as 快捷键样式表
lazy from ..ui_基础界面组件 import 模态规格
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 模态样式表
lazy from .样式_参考 import 样式模块,所有样式 as 参考样式

__all__=[
    '快捷键设置行','快捷键设置行规格','快捷键速查规格',
    '读快捷键设置行规格','读快捷键速查规格',
    '所有样式','矢量图形','键帽','读目录行','读目录列','读配置表','排序列',
]

所有样式=(*参考样式,*快捷键样式表,*模态样式表)

快捷键状态变了='shortcuts/changed'#快捷键注册表重算完广播

核心动作顺序=frozendict({
    'shortcuts.open':0,
    'session.new':1,
    'sidebar.left.toggle':2,
    'session.search':3,
    'workspace.add':4,
    'session.rename':5,
    'session.fork':6,
    'session.archive':7,
    'settings.open':8,
    'fontSize.increase':9,
    'fontSize.decrease':10,
    'workspace.openLocal':11,
    'sidebar.right.toggle':12,
    'workspace.files':13,
    'browser.new':14,
    'terminal.new':15,
    'pane.split':16,
    'pane.fullscreen.toggle':17,
    'page.refresh':18,
    'page.close':19,
})
组名=frozendict({
    'application':'应用操作',
    'input':'消息输入',
    'menus':'菜单与弹层',
    'approval':'审批区域',
})
搜索路径=(
    'M10.28 5.86536C10.28 3.41381 8.29245 1.42644 5.84094 1.42627C3.38929 1.42627 1.40186 3.4137 1.40186 5.86536C1.40203 8.31686 3.38939 10.3044 5.84094 10.3044C8.29234 10.3043 10.2799 8.31676 10.28 5.86536ZM11.4174 5.86536C11.4172 8.94498 8.92057 11.4416 5.84094 11.4418C2.76117 11.4418 0.263843 8.94509 0.263672 5.86536C0.263672 2.78548 2.76106 0.288086 5.84094 0.288086C8.92067 0.288258 11.4174 2.78559 11.4174 5.86536Z',
    'M13.7372 12.9078L12.9323 13.7127L9.9732 10.7536L10.7781 9.94867L13.7372 12.9078Z',
)
刷新路径=(
    'M14.5001 8C14.5 9.28552 14.1188 10.5422 13.4045 11.611C12.6903 12.6799 11.6752 13.5129 10.4875 14.0049C9.29982 14.4968 7.99295 14.6255 6.73212 14.3747C5.4713 14.124 4.31314 13.505 3.4041 12.596C2.49514 11.687 1.87614 10.5288 1.62537 9.26798C1.37459 8.00716 1.50331 6.70028 1.99525 5.51261C2.48719 4.32494 3.32025 3.30981 4.3891 2.59557C5.45795 1.88134 6.71458 1.50008 8.0001 1.5C9.9001 1.5 11.7001 2.3 13.0001 3.6L14.5001 5.1',
    'M14.4999 1.5V5.1H10.8999',
)
速查外壳=模态规格(
    打开=True,
    无头=True,
    标题='快捷键',
    关闭文案='关闭快捷键',
    说明=None,
    正文=None,
    页脚=None,
    关闭=None,
    类名='',
    内容类='',
)


@数据类(frozen=True)
class 快捷键设置行规格:
    '设置行的快捷键服务与打开动作。动作缺席时不响应'
    快捷键:object
    打开:object|None=None


@数据类(frozen=True)
class 快捷键速查规格:
    '速查要读的存储、快捷键服务、五个动作与设备。缺席的键在实际调用处抛错'
    存储:object
    快捷键:object
    关闭:object
    搜索:object
    编辑:object
    录制:object
    描述绑定:object
    运行时:object
    平台:object


def 读快捷键设置行规格(属性:object)->快捷键设置行规格:
    '份额只在这里读一次。快捷键 缺席时抛 KeyError，宿主必须给'
    if type(属性) is not dict:
        raise TypeError('快捷键设置行份额必须是 dict')
    存储=属性.get('存储')
    打开=None if 存储 is None else 存储.读快照().打开
    return 快捷键设置行规格(快捷键=属性['快捷键'],打开=打开)


def 读快捷键速查规格(属性:object)->快捷键速查规格:
    '份额只在这里读一次。存储与快捷键缺席时抛 KeyError，宿主必须给'
    if type(属性) is not dict:
        raise TypeError('快捷键速查份额必须是 dict')
    存储=属性['存储']
    return 快捷键速查规格(
        存储=存储,
        快捷键=属性['快捷键'],
        关闭=存储.关闭,
        搜索=存储.搜索,
        编辑=属性['edit'],
        录制=属性['recording'],
        描述绑定=属性['describeBinding'],
        运行时=属性['runtime'],
        平台=属性['platform'],
    )


class 矢量图形(svg):
    '不进辅助技术的矢量。窄门面不建节点，这里只交描述'
    def __init__(自身,路径列:object,类名:object,宽:int,高:int,视图:str,描边:object):
        属性={
            'width':str(宽),
            'height':str(高),
            'viewBox':视图,
            'fill':'none',
            'aria-hidden':'true',
            'data-dsh-css':样式模块,
        }
        if 描边:
            属性['stroke-width']='1'
        if 类名 is not None and 类名!='':
            属性['class']=类名
        路=[]
        for 数据 in 路径列:
            笔={'d':数据}
            if 描边:
                笔['stroke']='currentColor'
            else:
                笔['fill']='currentColor'
            路.append(path(笔))
        super().__init__(属性,*路)


def 键帽(键列:object,类名:str)->object:
    '外层用参考样式做键帽，内层用共享快捷键。只交描述，不建节点'
    内=快捷键组(键列)
    return span({
        'data-dsh-css':样式模块,
        'class':类名,
    },内,样式={'display':'inline-flex','align-items':'center'})


def 读目录行(行:object)->dict:
    '一条目录行只在这里读一次'
    if type(行) is not dict:
        raise TypeError('快捷键目录的每一项必须是 dict')
    标签=行.get('label')
    键列=行.get('keys')
    别名=行.get('aliases')
    组=行.get('group')
    return {
        'id':行.get('id'),
        'label':'' if 标签 is None else str(标签),
        'keys':() if 键列 is None else tuple(键列),
        'aria':行.get('aria'),
        'aliases':() if 别名 is None else tuple(别名),
        'group':'application' if 组 is None else 组,
        'binding':行.get('binding'),
        'modified':行.get('modified') is True,
    }


def 读目录列(原文:object)->list:
    '目录缺席或为 None 时是空表，否则必须是 list 或 tuple'
    if 原文 is None:
        return []
    if type(原文) not in (list,tuple):
        raise TypeError('快捷键目录必须是 list 或 tuple')
    列=[]
    for 行 in 原文:
        列.append(读目录行(行))
    return 列


def 读配置表(配置:object)->tuple:
    '配置快照的只读字段：状态、修订、档案表'
    if type(配置) is not dict:
        raise TypeError('快捷键配置快照必须是 dict')
    状态=配置.get('status')
    状态='' if 状态 is None else 状态
    修订=配置.get('revision')
    原文档=配置.get('document')
    文档=原文档 if type(原文档) is dict else {}
    原档案=文档.get('profiles')
    档案=原档案 if type(原档案) is dict else {}
    return 状态,修订,档案


def 排序列(目录:object)->list:
    '停止放最后，然后核心顺序，再按 id'
    def 排序键(行:dict)->tuple:
        '一条目录行的顺序键'
        if 行['id']=='response.stop':
            停止=1
        else:
            停止=0
        序=核心动作顺序.get(行['id'],len(核心动作顺序))
        return (停止,序,行['id'])
    复本=list(目录)
    复本.sort(key=排序键)
    return 复本


class 快捷键设置行(组件):
    '通用设置里打开速查的那一行'
    __样式表__=所有样式
    __监听事件__=(快捷键状态变了,)
    必需份额=('快捷键','存储')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '本地没有状态，全部读份额与目录'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)

    def 读打开命令(自身,规格:快捷键设置行规格)->dict|None:
        '目录里的打开命令。没有就是 None'
        for 行 in 规格.快捷键.读目录():
            if type(行) is dict and 行.get('id')=='shortcuts.open':
                return 行
        return None

    def 渲染(自身)->object:
        '标题、说明与按钮。键位提示写在按钮的无障碍属性上'
        规格=读快捷键设置行规格(自身.属性)
        快捷=自身.读打开命令(规格)
        钮属性={
            'type':'button',
            'class':'button',
            'data-dsh-css':样式模块,
            'aria-label':'编辑快捷键',
            '被点击时':自身.点击_打开按钮,
        }
        if 快捷 is not None and 快捷.get('aria') is not None:
            钮属性['aria-keyshortcuts']=快捷['aria']
        return div({'class':'setting','data-dsh-css':样式模块},
            div({'class':'settingText','data-dsh-css':样式模块},
                div({'class':'settingTitle','data-dsh-css':样式模块},
                    '快捷键'),
                p({'class':'settingDescription','data-dsh-css':样式模块},
                    '查看和编辑当前可用的快捷键和输入操作'),
            ),
            button(钮属性,'编辑快捷键'),
        )

    def 点击_打开按钮(自身,事件:object=None):
        '打开速查'
        规格=读快捷键设置行规格(自身.属性)
        if 规格.打开 is not None:
            规格.打开()
