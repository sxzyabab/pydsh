'侧边聊天的两个对话框：改名与停止并归档。两者都只读控制器上的当前目标'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,input,li,span,text,ul
lazy from ...客户端.ui_基础界面组件 import 按钮,模态,组件
lazy from .控制器 import 通知变了
lazy from .样式_侧边聊天 import 样式模块,所有样式
if 仅类型检查:
    from .控制器 import 侧边重命名目标,侧边归档确认

__all__=['侧边改名对话框','侧边归档确认框','活动行']


def 活动行(条目:object)->str:
    '一条将被停止的工作。种类与明细都由宿主给出'
    种类=条目.get('kind') if isinstance(条目,dict) else None
    明细=条目.get('items') or []
    名字=[]
    for 项 in 明细:
        名字.append(str(项.get('label') or 项.get('id') or ''))
    列表='、'.join(名字)
    if 种类=='turn':
        return '正在进行的回合'
    if 种类=='subagent':
        return '子智能体 '+str(len(名字))+' 个：'+列表
    if 种类=='job':
        return '后台任务 '+str(len(名字))+' 个：'+列表
    if 种类=='schedule':
        return '定时任务 '+str(len(名字))+' 个：'+列表
    return '其它工作：'+列表


def 错误行(错误:object)->object:
    '一条红色说明。没有错误时也占位，只是藏起来'
    return div({'class':'dialogError','data-dsh-css':样式模块,'role':'alert',
        'hidden':错误==None},text('' if 错误==None else str(错误)))


class 侧边改名对话框(组件):
    '改名对话框。草稿、进行中与错误都留在实例上'
    __样式表__=所有样式
    必需份额=('控制器',)
    __监听事件__=(通知变了,)

    def __init__(自身,属性:dict):
        '草稿从打开时的标题起'
        super().__init__(属性)
        自身.草稿=''
        自身.正在=False
        自身.错误=None
        自身.已开=None

    def 同步(自身)->侧边重命名目标|None:
        '目标换过一次就重置草稿'
        目标=自身.属性['控制器'].读重命名目标()
        if 目标 is 自身.已开:
            return 目标
        自身.已开=目标
        自身.正在=False
        自身.错误=None
        自身.草稿='' if 目标==None else 目标.标题
        return 目标

    def 子组件(自身):
        '目标在就摆一张对话框'
        目标=自身.同步()
        if 目标==None:
            return ()
        yield ('对话框',模态,{
            'open':True,
            'title':'重命名侧边对话',
            'closeLabel':'关闭',
            'onClose':自身.关闭,
            'children':[
                input({
                    'type':'text','class':'renameInput','data-dsh-css':样式模块,
                    'value':自身.草稿,'aria-label':'侧边对话名称',
                    'data-modal-autofocus':'','disabled':自身.正在,
                    '输入中时':自身.输入时,'键按下时':自身.按键,'聚焦时':自身.聚焦,
                }),
                错误行(自身.错误),
            ],
            'footer':[
                按钮(子节点='取消',变体='outline',按下=自身.关闭,禁用=自身.正在),
                按钮(子节点='重命名',变体='primary',按下=自身.确认,
                    禁用=自身.正在 or 自身.草稿.strip()==''),
            ],
        })

    def 渲染(自身)->object:
        '对话框自己挂到页面上，这一层不占布局'
        坑=自身.取坑('对话框')
        if 坑==None:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},坑)

    def 聚焦(自身,事件:object):
        '选中全文，直接覆盖'
        事件.target.select()

    def 输入时(自身,事件:object):
        '只改草稿，不重画'
        自身.草稿=事件.target.value
        自身.错误=None

    def 按键(自身,事件:object):
        '回车提交；组合输入中的回车交给输入法'
        if 事件.key!='Enter' or 事件.isComposing:
            return
        事件.preventDefault()
        自身.确认()

    def 关闭(自身):
        '进行中不许关'
        if 自身.正在:
            return
        自身.属性['控制器'].关闭重命名()

    def 确认(自身):
        '提交草稿；空标题不提交'
        目标=自身.同步()
        剪=自身.草稿.strip()
        if 目标==None or 自身.正在 or 剪=='':
            return
        自身.正在=True
        自身.错误=None
        自身.刷新()
        try:
            自身.属性['控制器'].重命名(目标.会话标识,剪)
        except Exception as 原因:
            自身.正在=False
            自身.错误=原因.args[0] if len(原因.args)>0 else str(原因)
            自身.刷新()
            return
        自身.正在=False
        自身.属性['控制器'].关闭重命名()


class 侧边归档确认框(组件):
    '来源被宿主拒绝归档时问一句：是否停掉工作再归档'
    __样式表__=所有样式
    必需份额=('控制器',)
    __监听事件__=(通知变了,)

    def __init__(自身,属性:dict):
        '进行中与错误留在实例上'
        super().__init__(属性)
        自身.正在=False
        自身.错误=None
        自身.已开=None

    def 同步(自身)->侧边归档确认|None:
        '目标换了就清掉进行中的状态'
        目标=自身.属性['控制器'].读归档确认()
        if 目标 is 自身.已开:
            return 目标
        自身.已开=目标
        自身.正在=False
        自身.错误=None
        return 目标

    def 子组件(自身):
        '目标在就摆一张确认框，并把将被停掉的工作列出来'
        目标=自身.同步()
        if 目标==None:
            return ()
        子=[
            ul({'class':'activityList','data-dsh-css':样式模块,
                'aria-label':'将被停止的工作'},
                *[li({},text(活动行(条目))) for 条目 in 目标.活动]),
        ]
        if 自身.正在:
            子.append(div({'class':'dialogStatus','data-dsh-css':样式模块,
                'role':'status'},text('正在停止并归档…')))
        子.append(错误行(自身.错误))
        yield ('确认框',模态,{
            'open':True,
            'title':'停止并归档这场侧边对话？',
            'description':('“'+目标.显示标题+'”还有正在进行的工作。归档会先停止它们，'
                '之后可以从归档里恢复这场对话，被停掉的工作不会自动继续。'),
            'closeLabel':'关闭',
            'onClose':自身.关闭,
            'children':子,
            'footer':[
                按钮(子节点='取消',变体='outline',按下=自身.关闭,禁用=自身.正在),
                按钮(子节点='停止并归档',变体='outline',附加类='dangerAction',
                    按下=自身.确认,禁用=自身.正在),
            ],
        })

    def 渲染(自身)->object:
        '确认框自己挂到页面上，这一层不占布局'
        坑=自身.取坑('确认框')
        if 坑==None:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},坑)

    def 关闭(自身):
        '进行中不关'
        if 自身.正在:
            return
        自身.属性['控制器'].关闭归档确认()

    def 确认(自身):
        '停掉工作再归档。控制器自己负责收起这张框'
        目标=自身.同步()
        if 目标==None or 自身.正在:
            return
        自身.正在=True
        自身.错误=None
        自身.刷新()
        自身.属性['控制器'].停止并归档(目标.会话标识)
