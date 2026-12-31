'聊天视图组件。每一行交给带键的渲染席，流程与导航各占一格'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,text
lazy from ....ui_基础界面组件 import Markdown委托提供方
lazy from ....ui_基础界面组件 import 模态
lazy from ....ui_渲染器 import 页面节点工具
lazy from ....ui_基础界面组件 import 组件
lazy from .....工具.工作区路径 import 工作区路径工具
lazy from ..卡片.回合导航器 import 回合导航器
lazy from ..样式_聊天视图 import 样式模块,所有样式
lazy from .聊天视图规格 import 聊天视图字段读取,聊天视图规格,聊天视图规格读取
lazy from .渲染条目 import 聊天变了,会话变了,投影变了,呈现变了,会话列表变了

__all__=['聊天视图','所有样式']


class 聊天视图(组件):
    '聊天槽。每一行交给带键的渲染席'
    __样式表__=所有样式
    需要页面能力=True
    必需份额=('聊天目标','会话','对话绑定','投影','呈现','会话面',
        'renderSlot')
    __监听事件__=(聊天变了,会话变了,投影变了,呈现变了,会话列表变了)#聊天快照要订阅才激活，不订第一次读到空

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，打开错误留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开错误=None
        自身.打开忙=False
        自身.打开序号=0
        自身.委托=Markdown委托提供方({})

    def 子组件(自身)->tuple:
        '导航轨与打开失败的对框各占一格'
        规格=聊天视图规格读取.读聊天视图规格(自身.属性)
        声明=[]
        if len(规格.回合轨)>0:
            声明.append(('导航',回合导航器,{
                'items':规格.回合轨,
                'activeTurn':None,
                'busyTurn':None,
            }))
        if 自身.打开错误 is not None:
            声明.append(('错误框',模态,自身.错误框份额()))
        return tuple(声明)

    def 错误框份额(自身)->dict:
        '打开失败的对话框份额。页脚两颗按钮是描述，点击交给这两个方法'
        错误=自身.打开错误
        说明=聊天视图字段读取.取字段(错误,'message') if type(错误) is dict else None
        return {
            'open':True,
            'onClose':自身.关掉打开错误,
            'closeLabel':'关闭',
            'title':'无法打开文件',
            'description':说明,
            'footer':[
                button({
                    'type':'button',
                    'class':'modalAction',
                    'data-dsh-css':样式模块,
                    '被点击时':自身.关掉打开错误,
                },text('取消')),
                button({
                    'type':'button',
                    'class':'modalAction',
                    'data-dsh-css':样式模块,
                    'disabled':自身.打开忙,
                    '被点击时':自身.重试打开,
                },text('重试')),
            ],
        }

    def 渲染(自身)->object:
        '列与滚动盒，末尾是回合垫'
        规格=聊天视图规格读取.读聊天视图规格(自身.属性)
        列属性={
            'class':'column',
            'data-dsh-css':样式模块,
            'data-chat-flow':'',
        }
        列子=list(自身.前缀描述(规格))
        列子.extend(页面节点工具.收集节点(自身.画流(规格)))
        列=div(列属性,*列子)
        垫=div({
            'class':'turnSpacer',
            'data-dsh-css':样式模块,
            'data-chat-turn-spacer':'',
            'aria-hidden':'true',
        })
        滚盒=div({
            'class':'scroll',
            'data-dsh-css':样式模块,
            'data-chat-scroll':'',
        },列,垫)
        子=[div({'class':'root','data-dsh-css':样式模块},滚盒)]
        导航坑=自身.取坑('导航')
        if 导航坑 != None:
            子.append(导航坑)
        错误坑=自身.取坑('错误框')
        if 错误坑 != None:
            子.append(错误坑)
        return div({'class':'frame','data-dsh-css':样式模块},*子)

    def 画流(自身,规格:聊天视图规格)->tuple:
        '问流程槽位，结果收成节点列表'
        槽=规格.渲染槽
        if not callable(槽):
            return ()

        #委托先换上打开文件和图片文案，再包住这一次流程槽调用
        委托属性={
            'openFile':自身.请求打开,
            'openExternalLink':规格.外链,
            'fileImages':{
                'resolve':自身.解析图,
                'labels':{
                    'open':'查看大图',
                    'loading':'加载图片…',
                    'failed':'图片无法预览',
                    'dialog':'图片预览',
                    'close':'关闭图片预览',
                },
            },
        }
        自身.委托.更新(委托属性)
        #属主把这一轮条目、待定和打开动作交给流程
        属主={
            'entries':规格.条目,
            'pendingInputs':规格.待定,
            'lastInputTurn':规格.观察.最后回合
            if 规格.观察 is not None else None,
            'deferCollapse':规格.推迟完成,
            'cwd':规格.工作目录,
            'openFile':自身.请求打开,
            'inspectCall':规格.检查调用,
            'forkAt':规格.分叉,
            'loadImage':规格.载图,
            'fileMentions':规格.文件提及,
        }
        自身.委托.进入()
        try:
            流=槽('conversation.chat.flow',属主)
        finally:
            自身.委托.拆除()
        return tuple(页面节点工具.收集节点(流))

    def 解析图(自身,路径:str)->str|None:
        '相对工作目录的图片'
        能力=自身.属性['页面能力']
        try:
            基址=能力.基地址()
        except Exception:
            基址=''
        工作目录=聊天视图规格读取.读聊天视图规格(自身.属性).工作目录
        return 聊天视图字段读取.文件媒体(基址,工作区路径工具.解析工作区路径(工作目录,路径))

    def 请求打开(自身,路径:str,选项:dict|None=None):
        '打开失败就留在页内对话框里'
        #序号先加一，过期的完成不能再改对话框
        自身.打开序号+=1
        序号=自身.打开序号
        自身.打开忙=True
        打开=自身.属性.get('openFile')
        if not callable(打开):
            自身.打开忙=False
            return
        try:
            if 选项 is None:
                打开(路径)
            else:
                打开(路径,选项)
        except Exception as 错误:
            if 序号!=自身.打开序号:
                return
            自身.打开错误={
                'path':路径,
                'message':聊天视图字段读取.打开失败说明(错误,'无法打开此文件'),
            }
            自身.打开忙=False
            自身.刷新()
            return

        #还是这一次才清错误；原先开着框才刷新
        if 序号!=自身.打开序号:
            return
        曾错=自身.打开错误 is not None
        自身.打开错误=None
        自身.打开忙=False
        if 曾错:
            自身.刷新()

    def 关掉打开错误(自身):
        '忽略还在飞的那一次'
        自身.打开序号+=1
        自身.打开错误=None
        自身.打开忙=False
        自身.刷新()

    def 重试打开(自身):
        '再打开同一路径'
        错误=自身.打开错误
        if type(错误) is dict and 'path' in 错误:
            自身.请求打开(错误['path'])

    def 前缀描述(自身,规格:聊天视图规格)->list:
        '载入提示、历史错误和更早按钮'
        子=[]
        if 规格.打开态=='loading':
            子.append(div({
                'class':'hint',
                'data-dsh-css':样式模块,
            },text('载入历史…')))
        if 规格.打开态=='error' and type(规格.历史加载错误) is dict:
            文='历史加载失败：'+str(聊天视图字段读取.取字段(规格.历史加载错误,'message')) \
                +'（'+str(聊天视图字段读取.取字段(规格.历史加载错误,'code'))+'）'
            子.append(div({
                'class':'openError',
                'data-dsh-css':样式模块,
            },text(文)))
        if 规格.还有:
            文='加载中…' if 规格.正加载 else '加载更早'
            钮属性={
                'type':'button',
                '被点击时':自身.点击_更早按钮,
            }
            if 规格.正加载:
                钮属性['disabled']=True
            子.append(div({
                'class':'older',
                'data-dsh-css':样式模块,
            },button(钮属性,text(文))))
        return 子

    def 点击_更早按钮(自身,事件:object=None):
        '再要一页更早的历史'
        加载=聊天视图规格读取.读聊天视图规格(自身.属性).加载更早
        if callable(加载):
            加载()
