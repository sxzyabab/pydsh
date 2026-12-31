'会话改名：菜单一行，以及浮层里的改名对话框'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span
lazy from ..ui_基础界面组件 import 模态
lazy from ..ui_基础界面组件 import 输入框
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 材料图标
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_通用设置 import 快捷键变了
lazy from .快捷键 import 快捷控制变了
lazy from .行基础 import 行基础工具
lazy from .样式_浏览区 import 样式模块,所有样式
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['重命名会话菜单项','会话改名对话框']


@数据类(frozen=True)
class 重命名菜单项规格:
    '改名菜单项的只读形状'
    会话号:object
    显示标题:str
    快捷:object
    请求改名:object


class 重命名会话菜单项(组件):
    '用当前标题打开改名对话框'
    __监听事件__=(快捷键变了,)

    def 规格(自身)->重命名菜单项规格:
        '这一轮的规格'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('改名菜单项份额必须是 dict')
        快捷=属性.get('快捷键')
        标题=属性.get('displayTitle')
        if 快捷 is None:
            快捷行=None
        else:
            快捷行=None
            for 行 in 快捷.读目录() or []:
                if 行['id']=='session.rename':
                    快捷行=行
                    break
        return 重命名菜单项规格(
            会话号=属性['sessionId'],
            显示标题='' if 标题 is None else str(标题),
            快捷=快捷行,
            请求改名=属性['requestSessionRename'],
        )

    def 渲染(自身)->元素:
        '一行菜单项'
        规格=自身.规格()

        def 点击_改名(_事件:JavaScript对象|None=None):
            '请求改名'
            规格.请求改名(规格.会话号,规格.显示标题)

        return 行基础工具.菜单行('重命名',材料图标('edit',14),点击_改名)


@数据类(frozen=True)
class 改名对话框规格:
    '改名对话框的只读形状。请求缺席时不画'
    请求:object
    改名:object
    结束:object


class 改名对话框工具:
    '改名对话框份额'

    @staticmethod
    def 读改名对话框规格(属性:dict)->改名对话框规格:
        '快捷控制的快照里给出改名目标，renameSession 与 settleSessionRename 必须有'
        if type(属性) is not dict:
            raise TypeError('会话改名份额必须是 dict')
        return 改名对话框规格(
            请求=属性['快捷控制'].读快照().改名目标,
            改名=属性['renameSession'],
            结束=属性['settleSessionRename'],
        )


class 会话改名对话框(组件):
    '没有请求时不画。草稿按会话号留在实例上'
    __样式表__=所有样式
    __监听事件__=(快捷控制变了,)
    必需份额=('快捷控制','renameSession','settleSessionRename')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '草稿、进行中与错误留在实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.草稿=''
        自身.正在=False
        自身.错误=None
        自身.已请求=None

    def 同步请求(自身)->object:
        '换了一次请求就用它的当前标题做草稿'
        请求=自身.属性['快捷控制'].读快照().改名目标
        if 请求 is not 自身.已请求:
            自身.已请求=请求
            自身.正在=False
            自身.错误=None
            自身.草稿='' if 请求 is None else str(请求.get('currentTitle') or '')
        return 请求

    def 子组件(自身):
        '模态、输入框、错误行与两个按钮'
        请求=自身.同步请求()
        if 请求 is None:
            return
        挡住=自身.正在 or 自身.草稿.strip()==''
        yield ('对话框',模态,{
            'open':True,
            'onClose':自身.关闭,
            'closeLabel':'关闭',
            'title':'重命名会话',
            'children':[
                输入框({
                    'class':'renameInput','data-dsh-css':样式模块,
                    'value':自身.草稿,'aria-label':'会话名称',
                    'autofocus':True,'onFocus':自身.聚焦,'onInput':自身.输入时,
                    'onKeyDown':自身.按键,'disabled':自身.正在,
                }),
                 div({
                    'class':'renameError','data-dsh-css':样式模块,
                    'role':'alert','hidden':自身.错误 is None,
                },'' if 自身.错误 is None else str(自身.错误)),
            ],
            'footer':[
                按钮(子节点='取消',变体='outline',附加类='modalAction',
                    按下=自身.关闭,禁用=自身.正在),
                按钮(子节点='重命名',变体='primary',附加类='modalAction',
                    按下=自身.确认,禁用=挡住),
            ],
        })

    def 渲染(自身)->元素:
        '对话框自己占满浮层，包裹不占布局'
        子=[]
        坑=自身.取坑('对话框')
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 聚焦(自身,事件:JavaScript对象):
        '选中全文'
        事件.target.select()

    def 输入时(自身,事件:JavaScript对象):
        '改草稿并清掉错误'
        自身.草稿=事件.target.value
        自身.错误=None
        自身.刷新()

    def 按键(自身,事件:JavaScript对象):
        '回车提交，组合中的回车除外'
        if 事件.key=='Enter' and not 事件.isComposing:
            事件.preventDefault()
            自身.确认()

    def 关闭(自身):
        '正在改名时不关'
        if 自身.正在:
            return
        改名对话框工具.读改名对话框规格(自身.属性).结束()

    def 确认(自身):
        '提交当前草稿。空标题不行'
        规格=改名对话框工具.读改名对话框规格(自身.属性)
        请求=规格.请求
        剪=自身.草稿.strip()
        if 请求 is None or 自身.正在 or 剪=='':
            return
        自身.正在=True
        自身.错误=None
        自身.刷新()
        try:
            规格.改名(请求['sessionId'],剪)
        except Exception as 原因:
            自身.正在=False
            自身.错误=原因.args[0] if len(原因.args)>0 else str(原因)
            自身.刷新()
            return
        自身.正在=False
        规格.结束()
