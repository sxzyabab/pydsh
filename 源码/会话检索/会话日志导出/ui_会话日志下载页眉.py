'会话页眉上的更多菜单：下载日志，反馈插件在时再多一项'
from __future__ import annotations
lazy from pywebbridge.元素 import a,div
lazy from ...客户端.ui_基础界面组件 import 按钮
lazy from ...客户端.ui_基础界面组件 import 菜单
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import 描边图标工具,常规描边
lazy from .ui_会话日志下载对话框 import 会话日志下载对话框
lazy from .控制器 import 下载状态变了,准备中条目
lazy from .样式_会话日志下载页眉 import 样式模块,所有样式

__all__=['下载链接工具','会话日志下载页眉动作']

省略号路径=[#省略号，填充不随描边变粗
    {'d':'M3 9C3.55228 9 4 8.55228 4 8C4 7.44772 3.55228 7 3 7C2.44772 7 2 7.44772 2 8C2 8.55228 2.44772 9 3 9Z','fill':'currentColor'},
    {'d':'M8 9C8.55228 9 9 8.55228 9 8C9 7.44772 8.55228 7 8 7C7.44772 7 7 7.44772 7 8C7 8.55228 7.44772 9 8 9Z','fill':'currentColor'},
    {'d':'M13 9C13.5523 9 14 8.55228 14 8C14 7.44772 13.5523 7 13 7C12.4477 7 12 7.44772 12 8C12 8.55228 12.4477 9 13 9Z','fill':'currentColor'},
]


class 下载链接工具:
    '把一条已经准备好的下载路由交给浏览器下载管理器'
    @staticmethod
    def 触发下载(页面:object,网址:str,文件名:str):
        '建一个临时锚并点它，下载由浏览器自己接管'
        锚=页面.创建元素(a({'href':网址,'download':文件名}))
        锚.click()


class 会话日志下载页眉动作(组件):
    '页眉右侧的更多菜单，以及这一会话的导出对话框'
    __样式表__=所有样式
    需要页面能力=True#下载要在这一页上挂一个临时链接
    必需份额=('sessionId','下载','request','dismiss','openFeedback')
    __监听事件__=(下载状态变了,)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记菜单开合与这一轮的菜单条目'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已打开=False
        自身.忙碌=False
        自身.反馈可用=False
        自身.菜单项=[]

    def 计算菜单条目(自身):
        '按快照算这一轮的菜单条目与忙碌'
        条目=自身.取条目()
        自身.忙碌=isinstance(条目,准备中条目)
        自身.反馈可用=自身.属性['下载'].读反馈可用() is True
        菜单项=[{'id':'download','label':'下载 Session 日志','disabled':自身.忙碌}]
        if 自身.反馈可用:
            菜单项.append({'id':'feedback','label':'反馈'})
        自身.菜单项=菜单项

    def 计算锚钮(自身)->object:
        '更多按钮。菜单开着时它就是菜单的锚，关着时它自己站在根里'
        return 按钮(
            子节点=描边图标工具.描边图标({'size':16},'0 0 16 16',省略号路径,16,常规描边),
            尺寸='sm',
            附加类='moreButton',
            无障碍名='更多操作',
            按下=自身.切菜单,
            额外属性={
                'aria-haspopup':'menu',
                'aria-expanded':'true' if 自身.已打开 else 'false',
                'aria-busy':'true' if 自身.忙碌 else 'false',
            },
        )

    def 子组件(自身):
        '菜单开着才声明，锚是这一轮现造的更多按钮；对话框一直挂在根上'
        自身.计算菜单条目()#子组件先于渲染跑，这一轮的条目在这里算出来
        if 自身.已打开 is True:
            yield ('菜单',菜单,{
                'open':True,
                'align':'end',
                'compact':True,
                'items':自身.菜单项,
                'onClose':自身.关菜单,
                'onSelect':自身.选中,
                'anchor':自身.计算锚钮(),
            })
        yield ('对话框',会话日志下载对话框,自身.属性)

    def 渲染(自身)->object:
        '外壳不占布局。菜单关着时根里是那颗更多按钮，开着时换成菜单根'
        菜单坑=自身.取坑('菜单')
        根子=[自身.计算锚钮() if 菜单坑 is None else 菜单坑]
        对话坑=自身.取坑('对话框')
        if 对话坑 is not None:
            根子.append(对话坑)
        return div({'style':'display:contents','data-dsh-css':样式模块},*根子)

    def 切菜单(自身):
        '开或关更多菜单'
        自身.已打开=not 自身.已打开
        自身.刷新()

    def 关菜单(自身):
        '收起菜单'
        自身.已打开=False
        自身.刷新()

    def 选中(自身,标识:str):
        '下载，或打开反馈草稿'
        自身.已打开=False
        if 标识=='feedback':
            自身.属性['openFeedback'](自身.属性['sessionId'])
        else:
            自身.属性['request'](自身.属性['sessionId'],自身.属性['页面能力'].会话)
        自身.刷新()

    def 取条目(自身)->object:
        '这一会话的下载条目'
        return 自身.属性['下载'].读快照().读条目(自身.属性['sessionId'])
