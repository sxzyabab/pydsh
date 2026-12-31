'归档：菜单一行、行尾一枚按钮，以及停止并归档的确认框'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,li,span,ul
lazy from ..ui_基础界面组件 import 模态
lazy from ..ui_基础界面组件 import 材料图标
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 图标按钮
lazy from ..ui_基础界面组件 import 组件
lazy from .行基础 import 行基础工具
lazy from .存储 import 工作区列表变了,归档请求变了
lazy from .样式_行 import 样式模块,所有样式
lazy from .样式_浏览区 import 样式模块 as 浏览区样式模块
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['归档会话菜单项','归档会话行按钮','会话归档确认框']


class 归档态工具:
    '会话是否已在归档集合里'

    @staticmethod
    def 是否归档(属性:dict,会话号:object)->bool:
        '当前归档集合里有没有这一条'
        return 会话号 in 属性['工作区'].读列表().归档会话标识


@数据类(frozen=True)
class 归档菜单项规格:
    '归档菜单项的只读形状'
    会话号:object
    归档:bool
    归档回调:object
    取消归档回调:object


class 归档会话菜单项(组件):
    '归档，或把已归档的行恢复'
    __监听事件__=(工作区列表变了,)

    def 规格(自身)->归档菜单项规格:
        '这一轮的规格'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('归档菜单项份额必须是 dict')
        会话号=属性['sessionId']
        return 归档菜单项规格(
            会话号=会话号,归档=归档态工具.是否归档(属性,会话号),
            归档回调=属性.get('archiveSession'),
            取消归档回调=属性.get('unarchiveSession'),
        )

    def 渲染(自身)->元素:
        '一行菜单项，动作前重读当前状态'
        规格=自身.规格()

        def 点击_归档(_事件:JavaScript对象|None=None):
            '归档或恢复'
            if 归档态工具.是否归档(自身.属性,规格.会话号):
                if 规格.取消归档回调 is not None:
                    规格.取消归档回调(规格.会话号)
            elif 规格.归档回调 is not None:
                规格.归档回调(规格.会话号)

        名='unarchive' if 规格.归档 else 'archive'
        文='取消归档' if 规格.归档 else '归档会话'
        return 行基础工具.菜单行(文,材料图标(名,14),点击_归档)


@数据类(frozen=True)
class 归档行按钮规格:
    '归档行按钮的只读形状'
    会话号:object
    归档:bool
    提示文:str
    图标名:str
    归档回调:object
    取消归档回调:object


class 归档会话行按钮(组件):
    '行尾的归档或恢复按钮'
    __样式表__=所有样式
    __监听事件__=(工作区列表变了,)
    必需份额=('工作区',)

    def 规格(自身)->归档行按钮规格:
        '这一轮的规格'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('归档行按钮份额必须是 dict')
        会话号=属性['sessionId']
        归档=归档态工具.是否归档(属性,会话号)
        return 归档行按钮规格(
            会话号=会话号,归档=归档,
            提示文='取消归档' if 归档 else '归档会话',
            图标名='unarchive-16' if 归档 else 'archive-16',
            归档回调=属性.get('archiveSession'),
            取消归档回调=属性.get('unarchiveSession'),
        )

    def 子组件(自身):
        '按钮。悬停在按钮上没有额外说明，读屏名就是提示文'
        规格=自身.规格()
        yield ('钮',图标按钮,{
            'name':规格.图标名,'size':14,'class':'iconButton',
            'data-dsh-css':样式模块,'aria-label':规格.提示文,
            'onClick':自身.点击_归档按钮,
        })

    def 渲染(自身)->元素:
        '包裹不占布局'
        子=[]
        坑=自身.取坑('钮')
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 点击_归档按钮(自身,_事件:JavaScript对象|None=None):
        '归档或恢复。动作前重读当前状态'
        规格=自身.规格()
        if 归档态工具.是否归档(自身.属性,规格.会话号):
            if 规格.取消归档回调 is not None:
                规格.取消归档回调(规格.会话号)
            return
        if 规格.归档回调 is not None:
            规格.归档回调(规格.会话号)


@数据类(frozen=True)
class 归档确认规格:
    '确认框的只读形状。请求缺席时不画'
    请求:object
    停止并归档:object
    结束:object


class 归档确认工具:
    '归档确认框份额'

    @staticmethod
    def 读归档确认规格(属性:dict)->归档确认规格:
        '归档请求存储的快照就是请求。stopAndArchiveSession 与 settleSessionArchive 必须有'
        if type(属性) is not dict:
            raise TypeError('归档确认份额必须是 dict')
        return 归档确认规格(
            请求=属性['存储'].读快照(),
            停止并归档=属性['stopAndArchiveSession'],
            结束=属性['settleSessionArchive'],
        )



class 会话归档确认框(组件):
    '没有待确认时不画。有请求就展示将被停止的工作清单'
    __样式表__=所有样式
    __监听事件__=(归档请求变了,)
    必需份额=('存储','stopAndArchiveSession','settleSessionArchive')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '进行中与错误留在实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.正在=False
        自身.错误=None
        自身.已请求=None

    def 同步请求(自身)->object:
        '换了请求就清掉进行中与错误'
        请求=自身.属性['存储'].读快照()
        if 请求 is 自身.已请求:
            return 请求
        自身.已请求=请求
        自身.正在=False
        自身.错误=None
        return 请求

    def 子组件(自身):
        '确认框按当前请求声明。两行提示都是描述，不另起组件'
        # 列出将被停止的工作，以及进行中和错误
        请求=自身.同步请求()
        if 请求 is None:
            return
        清单=[]
        for 条目 in 请求.get('activity') or []:
            项目=条目.get('items') or []
            名称='、'.join(str(项.get('label') or 项.get('id') or '') for 项 in 项目)
            个数=len(项目)
            种类=条目.get('kind')
            if 种类=='turn':
                行文='进行中的回合'
            elif 种类=='subagent':
                行文=f'{个数} 个运行中的子智能体：{名称}'
            elif 种类=='job':
                行文=f'{个数} 个后台任务：{名称}'
            elif 种类=='schedule':
                行文=f'{个数} 条定时提醒：{名称}'
            else:
                行文=f'{个数} 项其他工作（{种类}）'
            清单.append(li({},行文))
        子=[ul({
            'class':'archiveActivity','data-dsh-css':浏览区样式模块,
            'aria-label':'将被停止的工作',
        },*清单)]
        子.append(div({
            'class':'deleteStatus','data-dsh-css':浏览区样式模块,
            'role':'status','hidden':自身.正在 is not True,
        },'正在停止并归档…'))
        子.append(div({
            'class':'renameError','data-dsh-css':浏览区样式模块,
            'role':'alert','hidden':自身.错误 is None,
        },'' if 自身.错误 is None else str(自身.错误)))
        # 说明归档会先停工作，之后可从筛选里恢复
        yield ('确认框',模态,{
            'open':True,
            'onClose':自身.关闭,
            'closeLabel':'关闭',
            'title':'停止并归档此会话？',
            'description':(
                f'“{请求.get("displayTitle") or ""}”仍有正在进行的工作。'
                '归档会先停止这些工作；之后可在侧栏筛选“全部对话（显示已归档）”中恢复会话，'
                '被停止的工作不会自动继续。'),
            'children':子,
            'footer':[
                按钮(子节点='取消',变体='outline',附加类='modalAction',
                    按下=自身.关闭,禁用=自身.正在),
                按钮(子节点='停止并归档',变体='outline',
                    附加类='deleteAction modalAction',
                    按下=自身.确认,禁用=自身.正在),
            ],
        })

    def 渲染(自身)->元素:
        '确认框自己占满浮层，包裹不占布局'
        子=[]
        坑=自身.取坑('确认框')
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 关闭(自身):
        '进行中不关'
        if 自身.正在:
            return
        归档确认工具.读归档确认规格(自身.属性).结束()

    def 确认(自身):
        '先停再归档'
        规格=归档确认工具.读归档确认规格(自身.属性)
        请求=规格.请求
        if 请求 is None or 自身.正在:
            return
        自身.正在=True
        自身.错误=None
        自身.刷新()
        try:
            规格.停止并归档(请求['sessionId'])
        except Exception as 原因:
            自身.正在=False
            自身.错误=原因.args[0] if len(原因.args)>0 else str(原因)
            自身.刷新()
            return
        自身.正在=False
        规格.结束()
