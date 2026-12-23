'侧栏浏览区：整块组件本体，持有查询、搜索展开与本地交互状态'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ..ui_基础界面组件 import 组件
from ...工具.线程调度 import 线程调度器#搜索节流与复制反馈走进程内定时堆
from .浏览区读规格 import 读浏览快照,浏览快照
from .浏览区渲染 import 浏览区渲染
from .浏览区列表 import 浏览区列表
from .浏览区基础 import 净化查询,搜索等待毫秒,空会话,所有样式
from .存储 import 浏览状态变了,行提示变了,工作区列表变了
from .快捷键 import 快捷控制变了
from ..ui_会话 import 状态变了
from ..ui_通用设置 import 快捷键变了,槽位变了
from ..ui_布局 import 布局变了
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['工作区浏览区']

必需份额=(
    '存储','工作区','会话面','uiSession','布局','快捷键','快捷控制',
    '槽位','目录流洞','renderSlot','startSession','open',
    'searchSessions','searchResultLimit','requestSessionRename',
    'requestWorkspaceAction','unarchiveSession','createWorkspace',
    'closeAddWorkspace','requestAddWorkspace','setDirectoryBusy',
    'notifyArchivedNotOpenable','requestSearch',
)


class 工作区浏览区(浏览区渲染,浏览区列表,组件):
    '整块浏览区。查询与展开由这一份持有，行按标识占坑'
    __样式表__=所有样式
    __监听事件__=(浏览状态变了,行提示变了,工作区列表变了,状态变了,快捷键变了,
        快捷控制变了,布局变了,槽位变了)
    需要页面能力=True#搜索的等待定时走页面会话的排期
    必需份额=必需份额

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '本地交互状态：查询、搜索展开、水位、拖放、揭示号与远端检索页'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.查询=''
        自身.搜索展开=False
        自身.揭示号=None
        自身.远端={'query':'','status':'loading','items':[],'hasMore':False}
        自身.展开后搜索=False
        自身.宽=True
        自身.水位={}
        自身.会话拖=None
        自身.会话已放=False
        自身.上次账本键列=None
        自身.上次搜索请求=0
        自身.搜索定时:可调用|None=None
        自身.快照:浏览快照|None=None
        自身.查询已净=''
        自身.祖先键=set()
        自身.本轮计划=None

    def 子组件(自身):
        '头部控件、行与空态。渲染之前先声明，所以这里现读快照'
        快照=读浏览快照(自身.属性)
        自身.同步搜索请求(快照)
        自身.同步账本键(快照)
        自身.快照=快照
        自身.宽=快照.是否宽栏
        自身.查询已净=净化查询(自身.查询).strip()
        自身.祖先键=set()
        yield from 自身.头部声明(快照)
        yield from 自身.行声明(快照)
        yield ('空会话',空会话,{
            '仅归档':快照.归档筛选=='only',
            '离开归档':自身.清归档筛选,
        })

    def 渲染(自身)->元素:
        '快照由 子组件 备好，渲染只按它拼整块'
        return 自身.计算整块(自身.快照)

    def 同步搜索请求(自身,快照:浏览快照):
        '命令要求搜索时展开并聚焦，窄栏先请侧栏展开'
        请求=快照.快捷.搜索请求
        if 请求==自身.上次搜索请求 or 请求==0:
            return
        自身.上次搜索请求=请求
        自身.属性['closeAddWorkspace']()
        自身.搜索展开=True
        if not 快照.是否宽栏:
            自身.展开后搜索=True
            if 'expandSidebar' in 自身.属性:
                自身.属性['expandSidebar']()

    def 同步账本键(自身,快照:浏览快照):
        '键列变了才请求保留。写存储会同步通知自己刷新，无条件写就是自激回路'
        键列=list(快照.活动顺序)
        if 键列==自身.上次账本键列:
            return
        自身.上次账本键列=键列
        自身.属性['存储'].保留账本键(键列)

    def 点击_搜索按钮(自身,_事件:JavaScript对象|None=None):
        '展开并聚焦'
        if 自身.搜索展开 is not True:
            自身.属性['closeAddWorkspace']()
            自身.搜索展开=True
            自身.刷新()

    def 点击_清除按钮(自身,事件:JavaScript对象):
        '清空并收起'
        事件.stopPropagation()
        自身.查询=''
        自身.搜索展开=False
        自身.安排搜索()
        自身.刷新()

    def 点击_轨道(自身,_事件:JavaScript对象|None=None):
        '收起态下的搜索钮先请侧栏展开'
        自身.属性['requestSearch']()

    def 点击_添加按钮(自身,_事件:JavaScript对象|None=None):
        '打开添加'
        自身.属性['requestAddWorkspace']()

    def 改查询(自身,事件:JavaScript对象):
        '净化后写入并安排搜索'
        自身.查询=净化查询(事件.target.value)
        自身.安排搜索()
        自身.刷新()

    def 搜索键(自身,事件:JavaScript对象):
        'Escape 清空并收起'
        if 事件.key!='Escape':
            return
        自身.查询=''
        自身.搜索展开=False
        自身.安排搜索()
        自身.刷新()

    def 安排搜索(自身):
        '停止键入后向宿主请求内容命中'
        if 自身.搜索定时 is not None:
            自身.搜索定时()
            自身.搜索定时=None
        查询=净化查询(自身.查询).strip()
        自身.揭示号=None
        if 查询=='':
            自身.远端={'query':'','status':'idle','items':[],'hasMore':False}
            return
        自身.远端={'query':查询,'status':'loading','items':[],'hasMore':False}

        def 到时():
            '发出搜索'
            自身.搜索定时=None
            try:
                结果=自身.属性['searchSessions'](查询,None)
                自身.远端={
                    'query':查询,'status':'ready',
                    'items':结果.get('items') or [],
                    'hasMore':结果.get('hasMore') is True,
                }
            except Exception:
                自身.远端={
                    'query':查询,'status':'error','items':[],'hasMore':False,
                }
            自身.刷新()

        自身.搜索定时=线程调度器.排期(搜索等待毫秒,到时)

    def 清归档筛选(自身):
        '回到默认筛选'
        自身.属性['存储'].设归档筛选('default')

    def 打开(自身,会话号:object):
        '归档的会话不打开，只提示'
        快照=自身.属性['工作区'].读列表()
        if 会话号 in 快照.归档会话标识:
            自身.属性['notifyArchivedNotOpenable']()
            return
        自身.属性['open'](会话号)

    def 打开搜索结果(自身,会话号:object):
        '归档只提示。否则收起搜索并滚到那一行'
        快照=自身.属性['工作区'].读列表()
        if 会话号 in 快照.归档会话标识:
            自身.属性['notifyArchivedNotOpenable']()
            return
        自身.揭示号=会话号
        自身.查询=''
        自身.搜索展开=False
        自身.属性['open'](会话号)
        自身.刷新()

    def 拆除(自身):
        '停掉排着的搜索，再走外壳'
        if 自身.搜索定时 is not None:
            自身.搜索定时()
            自身.搜索定时=None
        super().拆除()
