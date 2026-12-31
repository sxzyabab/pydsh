'侧栏浏览区：整块组件本体，持有查询、搜索展开与本地交互状态'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import time
lazy from ..ui_基础界面组件 import 组件
lazy from ...工具.线程调度 import 线程调度器#搜索节流与复制反馈走进程内定时堆
lazy from .浏览区读规格 import 浏览快照,快捷状态规格,快捷目录工具,默认工作区名
lazy from .浏览区渲染 import 浏览区渲染
lazy from .浏览区列表 import 浏览区列表
lazy from .浏览区基础 import 查询净化工具,搜索等待毫秒,空会话,所有样式
lazy from .树 import 未分组键,扁平会话顺序键,浏览树工具
lazy from .存储 import 浏览状态变了,行提示变了,工作区列表变了
lazy from .快捷键 import 快捷控制变了
lazy from ..ui_会话 import 状态变了
lazy from ..ui_通用设置 import 快捷键变了,槽位变了
lazy from ..ui_布局 import 布局变了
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
        属性=自身.属性
        存储=属性['存储']
        查看=存储.读快照()
        会话面=属性['会话面']
        工作区注册=属性['工作区']
        工作区快照=工作区注册.读列表()
        列表=会话面.list.取快照()
        工作区列=[]
        for 工作区 in 工作区快照.条目:
            拷贝=工作区.转字典()
            拷贝['title']=浏览树工具.工作区显示标题(工作区.标题,默认工作区名)
            工作区列.append(拷贝)
        归档号=list(工作区快照.归档会话标识)
        置顶号=list(工作区快照.钉住会话标识)
        行态={
            'pinnedSessionIds':置顶号,
            'archivedSessionIds':归档号,
            'archivedFilter':查看.归档筛选,
        }
        主号=浏览树工具.主视图会话号(列表)
        当前空白=None
        if 主号 is not None:
            主记录=列表['byId'].get(主号)
            if 主记录 is not None and 主记录.get('blank'):
                当前空白=主号
        已入账=set()
        for 工作区 in 工作区列:
            for 号 in 工作区.get('sessionIds') or []:
                已入账.add(号)
        未分组成员=[号 for 号 in 列表['ids']
            if 号 in 列表['byId'] and 号 not in 已入账]

        def 排成员(成员号:list,账本键:object)->list:
            '按当前排序得到这一本的顺序，选中的空白排最前'
            if 查看.排序=='updated':
                基=浏览树工具.按近因排序(成员号,列表['byId'])
            else:
                基=浏览树工具.合并手动顺序(成员号,查看.手动顺序.get(账本键),列表['byId'],行态)
            空白=当前空白 if 当前空白 is not None and 当前空白 in 成员号 else None
            if 空白 is None:
                return list(基)
            return [空白]+[标识 for 标识 in 基 if 标识!=空白]

        有序工作区=[]
        for 工作区 in 工作区列:
            拷贝=dict(工作区)
            拷贝['sessionIds']=排成员(工作区.get('sessionIds') or [],工作区['workspaceId'])
            有序工作区.append(拷贝)
        有序未分组=排成员(未分组成员,未分组键)
        有序扁平=排成员(浏览树工具.会话成员标识(列表),扁平会话顺序键)
        活动顺序={工作区['workspaceId']:工作区['sessionIds'] for 工作区 in 有序工作区}
        活动顺序[未分组键]=有序未分组
        活动顺序[扁平会话顺序键]=有序扁平
        布局=属性.get('布局')
        面板开=布局 is not None and 布局.读活动面板标识() is not None
        槽位=属性.get('槽位')
        可添加=槽位 is not None and len(槽位.entries(属性['目录流洞']))>0
        快捷列=属性['快捷键'].读目录() if '快捷键' in 属性 else []
        面=属性.get('uiSession')
        if 面 is None:
            状态表={}
        else:
            状态表={}
            for 标识 in 会话面.list.取快照()['ids']:
                值=面.读状态(标识)
                if 值 is not None:
                    状态表[标识]=值
        控制=属性.get('快捷控制')
        if 控制 is None:
            快捷=快捷状态规格()
        else:
            状态=控制.读快照()
            快捷=快捷状态规格(
                搜索请求=状态.搜索请求,
                添加请求=状态.添加请求,
                目录忙=状态.目录忙,
                改名目标=状态.改名目标,
            )
        快照=浏览快照(
            是否宽栏=属性.get('wide') is not False,
            分组=查看.分组,
            排序=查看.排序,
            归档筛选=查看.归档筛选,
            展开表=dict(查看.分组展开),
            列表=列表,
            状态表=状态表,
            工作区列=工作区列,
            归档号=归档号,
            置顶号=置顶号,
            有序工作区=有序工作区,
            有序未分组=有序未分组,
            有序扁平=有序扁平,
            活动顺序=活动顺序,
            主号=主号,
            面板开=面板开,
            可添加=可添加,
            现在=int(time.time()*1000),
            快捷=快捷,
            搜索快捷=快捷目录工具.找快捷(快捷列,'session.search'),
            新建快捷=快捷目录工具.找快捷(快捷列,'session.new'),
            添加快捷=快捷目录工具.找快捷(快捷列,'workspace.add'),
            行态=行态,
        )
        自身.同步搜索请求(快照)
        自身.同步账本键(快照)
        自身.快照=快照
        自身.宽=快照.是否宽栏
        自身.查询已净=查询净化工具.净化查询(自身.查询).strip()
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
        自身.查询=查询净化工具.净化查询(事件.target.value)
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
        查询=查询净化工具.净化查询(自身.查询).strip()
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
