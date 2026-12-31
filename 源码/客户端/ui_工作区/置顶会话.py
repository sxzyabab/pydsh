'置顶：菜单一行与行尾一枚按钮。归档的行不提供置顶'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span
lazy from ..ui_基础界面组件 import 材料图标
lazy from ..ui_基础界面组件 import 图标按钮
lazy from ..ui_基础界面组件 import 组件
lazy from .行基础 import 行基础工具
lazy from .存储 import 工作区列表变了
lazy from .样式_行 import 样式模块,所有样式
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['置顶会话菜单项','置顶会话行按钮']


class 置顶态工具:
    '置顶与归档是否落在这一条会话上'

    @staticmethod
    def 读置顶态(属性:dict,会话号:object)->tuple:
        '当前是否置顶、是否归档。数据在注册表列表上'
        快照=属性['工作区'].读列表()
        return (会话号 in 快照.钉住会话标识,会话号 in 快照.归档会话标识)


@数据类(frozen=True)
class 置顶菜单项规格:
    '置顶菜单项的只读形状'
    会话号:object
    置顶:bool
    归档:bool
    置顶回调:object
    取消置顶回调:object


class 置顶会话菜单项(组件):
    '菜单里的置顶或取消置顶。归档行不画'
    __监听事件__=(工作区列表变了,)

    def 规格(自身)->置顶菜单项规格:
        '这一轮的规格'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('置顶菜单项份额必须是 dict')
        会话号=属性['sessionId']
        置顶,归档=置顶态工具.读置顶态(属性,会话号)
        return 置顶菜单项规格(
            会话号=会话号,置顶=置顶,归档=归档,
            置顶回调=属性.get('pinSession'),
            取消置顶回调=属性.get('unpinSession'),
        )

    def 渲染(自身)->元素:
        '一行菜单项，动作前重读当前状态'
        规格=自身.规格()
        if 规格.归档:
            return span({})

        def 点击_置顶(_事件:JavaScript对象|None=None):
            '置顶或取消'
            现置顶,现归档=置顶态工具.读置顶态(自身.属性,规格.会话号)
            if 现归档:
                return
            if 现置顶:
                if 规格.取消置顶回调 is not None:
                    规格.取消置顶回调(规格.会话号)
            elif 规格.置顶回调 is not None:
                规格.置顶回调(规格.会话号)

        名='push_pin' if 规格.置顶 else 'keep'
        文='取消置顶' if 规格.置顶 else '置顶会话'
        return 行基础工具.菜单行(文,材料图标(名,14),点击_置顶)


@数据类(frozen=True)
class 置顶行按钮规格:
    '置顶行按钮的只读形状'
    会话号:object
    置顶:bool
    归档:bool
    提示文:str
    图标名:str
    置顶回调:object
    取消置顶回调:object


class 置顶会话行按钮(组件):
    '行尾的置顶按钮。归档行不画'
    __样式表__=所有样式
    __监听事件__=(工作区列表变了,)
    必需份额=('工作区',)

    def 规格(自身)->置顶行按钮规格:
        '这一轮的规格'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('置顶行按钮份额必须是 dict')
        会话号=属性['sessionId']
        置顶,归档=置顶态工具.读置顶态(属性,会话号)
        return 置顶行按钮规格(
            会话号=会话号,置顶=置顶,归档=归档,
            提示文='取消置顶' if 置顶 else '置顶会话',
            图标名='pin-fill-16' if 置顶 else 'pin-outline-16',
            置顶回调=属性.get('pinSession'),
            取消置顶回调=属性.get('unpinSession'),
        )

    def 子组件(自身):
        '归档行没有按钮'
        if 自身.规格().归档:
            return
        yield ('钮',图标按钮,{
            'name':自身.规格().图标名,'size':14,'class':'iconButton',
            'data-dsh-css':样式模块,'aria-label':自身.规格().提示文,
            'onClick':自身.点击_置顶按钮,
        })

    def 渲染(自身)->元素:
        '包裹不占布局。归档时留空'
        子=[]
        坑=自身.取坑('钮')
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 点击_置顶按钮(自身,_事件:JavaScript对象|None=None):
        '置顶或取消。动作前重读当前状态'
        规格=自身.规格()
        现置顶,现归档=置顶态工具.读置顶态(自身.属性,规格.会话号)
        if 现归档:
            return
        if 现置顶:
            if 规格.取消置顶回调 is not None:
                规格.取消置顶回调(规格.会话号)
            return
        if 规格.置顶回调 is not None:
            规格.置顶回调(规格.会话号)
