'工作区改名与删除确认。挂在浮层槽上，一次只开一份对话框'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,input,span
lazy from ..ui_基础界面组件 import 模态
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 组件
lazy from .存储 import 工作区动作变了,工作区列表变了
lazy from .样式_浏览区 import 样式模块,所有样式
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['工作区动作对话框']


class 工作区动作对话框(组件):
    '一份请求一个对话框。进行中不许关，错误留在框里'
    __样式表__=所有样式
    __监听事件__=(工作区动作变了,工作区列表变了)
    必需份额=('存储','renameWorkspace','deleteWorkspace')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '草稿、进行中、错误与已认过的请求都留在实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.草稿=''
        自身.正在=False
        自身.错误=None
        自身.已提交=None
        自身.冲突=False

    def 请求(自身)->dict|None:
        '当前请求。没有就是 None'
        return 自身.属性['存储'].读快照()

    def 同步请求(自身)->dict|None:
        '换了请求就重置草稿与进行中'
        请求=自身.请求()
        标识=None if 请求 is None else (请求['workspaceId'],请求['action'])
        if 标识!=自身.已提交:
            自身.已提交=标识
            自身.正在=False
            自身.错误=None
            自身.冲突=False
            自身.草稿='' if 请求 is None else (请求.get('displayTitle') or '')
        return 请求

    def 存储标题(自身,工作区号:object,缺省:str)->str:
        '注册表里的标题。没有就沿用界面上的名字'
        for 项 in 自身.属性['工作区'].读列表().条目:
            if 项.标识==工作区号:
                return 项.标题 or 缺省
        return 缺省

    def 重名(自身,剪:str)->bool:
        '除自己以外还有同名的工作区'
        请求=自身.请求()
        if 请求 is None or 剪=='':
            return False
        for 项 in 自身.属性['工作区'].读列表().条目:
            if 项.标识!=请求['workspaceId'] and 项.标题==剪:
                return True
        return False

    def 挡住(自身)->bool:
        '改名时草稿空、没改动或重名都挡住'
        请求=自身.请求()
        if 自身.正在 or 请求 is None:
            return True
        剪=自身.草稿.strip()
        标题=自身.存储标题(请求['workspaceId'],请求.get('displayTitle') or '')
        return 剪=='' or 剪==标题 or 自身.冲突

    def 子组件(自身):
        '对话框按当前请求声明。框里的输入与提示都是描述，不另起组件'
        # 没有请求就不声明这一轮对话框
        请求=自身.同步请求()
        if 请求 is None:
            return
        # 改名时放输入和重名提示
        改名=请求['action']=='rename'
        子=[]
        if 改名:
            子.append(input({
                'type':'text','class':'renameInput','data-dsh-css':样式模块,
                'value':自身.草稿,'aria-label':'工作区名称',
                'data-modal-autofocus':'','disabled':自身.正在,
                '输入中时':自身.改草稿,'键按下时':自身.按键,'聚焦时':自身.聚焦,
            }))
            if 自身.冲突:
                子.append(div({
                    'class':'renameError','data-dsh-css':样式模块,
                    'role':'alert',
                },f'已存在名为“{自身.草稿.strip()}”的工作区。'))
        状态文=''
        if 自身.正在:
            状态文='正在改名…' if 改名 else '正在删除工作区…'
        子.append(div({
            'class':'deleteStatus','data-dsh-css':样式模块,'role':'status',
        },状态文))
        子.append(div({
            'class':'renameError','data-dsh-css':样式模块,'role':'alert',
        },'' if 自身.错误 is None else str(自身.错误)))
        # 改名与删除的标题、说明和确认钮不同
        if 改名:
            标题='重命名工作区'
            说明=None
            确认=按钮(子节点='重命名',变体='primary',附加类='modalAction',
                按下=自身.确认改名,禁用=自身.挡住())
        else:
            标题='删除工作区'
            说明=(f'将把“{请求.get("displayTitle") or ""}”从工作区列表中移除。'
                '文件夹与会话记录会保留，其会话将显示在“未分组”下。')
            确认=按钮(子节点='删除工作区',变体='outline',附加类='deleteAction modalAction',
                按下=自身.确认删除,禁用=自身.正在)
        yield ('对话框',模态,{
            'open':True,
            'onClose':自身.关闭,
            'closeLabel':'关闭',
            'title':标题,
            'description':说明,
            'children':子,
            'footer':[
                按钮(子节点='取消',变体='outline',附加类='modalAction',
                    按下=自身.关闭,禁用=自身.正在),
                确认,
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

    def 改草稿(自身,事件:JavaScript对象):
        '写草稿并重算冲突'
        自身.草稿=事件.target.value
        自身.错误=None
        自身.冲突=自身.重名(自身.草稿.strip())
        自身.刷新()

    def 按键(自身,事件:JavaScript对象):
        '回车提交。输入法组合中的回车不算'
        if 事件.key=='Enter' and not 事件.isComposing:
            事件.preventDefault()
            自身.确认改名()

    def 关闭(自身):
        '进行中不关'
        if 自身.正在:
            return
        自身.属性['存储'].清()

    def 确认改名(自身):
        '提交存储用的标题'
        请求=自身.请求()
        if 请求 is None or 自身.挡住():
            return
        自身.进行(自身.属性['renameWorkspace'],请求['workspaceId'],自身.草稿.strip())

    def 确认删除(自身):
        '删掉登记'
        请求=自身.请求()
        if 请求 is None or 自身.正在:
            return
        自身.进行(自身.属性['deleteWorkspace'],请求['workspaceId'])

    def 进行(自身,动作:可调用,*位置参数:object):
        '跑一次动作，成功就收起，失败把原因留在框里'
        自身.正在=True
        自身.错误=None
        自身.刷新()
        try:
            动作(*位置参数)
        except Exception as 原因:
            自身.正在=False
            自身.错误=原因.args[0] if len(原因.args)>0 else str(原因)
            自身.刷新()
            return
        自身.正在=False
        自身.属性['存储'].清()
