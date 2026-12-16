'轨迹视图：工具栏、时间线与账本的组合'
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import div
from ...ui_基础界面组件 import 组件
from ...ui_渲染器 import 收集节点
from ..表格.布局生成 import 派生轨迹布局#折叠
from ..表格.布局流式 import 追加轨迹流式布局#流式
from ..表格.轨迹表实现 import 轨迹表#账本
from ..支撑.轨迹记录 import 轨迹记录身份#稳定身份
from ..支撑.搜索索引 import 轨迹搜索索引#全文
from ..支撑.快照构建 import 空轨迹快照#目标还没起时的空快照
from .时间线 import 轨迹时间线焦点下标#焦点
from .视图投影 import 含调用,时间线块,最后格下标#投影
from .轨迹工具栏 import 轨迹工具栏#工具栏
from .轨迹时间线 import 轨迹时间线#总览
from .轨迹视图辅助 import 历史页节点数,轨迹视图辅助#分页与编号
from .样式_视图 import 样式模块,所有样式

__all__=['轨迹视图','样式模块','所有样式']


@数据类(frozen=True)
class 轨迹一轮:
    '这一轮交给工具栏、时间线和账本的三份份额'
    工具栏:object
    时间线:object
    账本:object

#组件订阅的事实名。发布方分别是对话绑定、界面会话与实测时长存储
轨迹变了='conversation/session-changed'#对话绑定广播
会话变了='session/view-invalidated'#界面会话广播
时长变了='trajectory/duration-changed'#实际时长存储广播


class 轨迹视图(轨迹视图辅助, 组件):
    '消费会话 trajectory 快照，折叠成轮次账本并支持加载更早历史'
    __样式表__=所有样式
    需要页面能力=True#时间线与账本都要这一页
    必需份额=('轨迹','会话','时长','loadOlder')
    __监听事件__=(轨迹变了,会话变了,时长变了)#轨迹、会话与时长开关变了就换自己这一棵

    def __init__(自身,属性=None,**关键字参数):
        '只存份额与本地状态，节点全由渲染算出'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.收起轮次=set()
        自身.收起助手=set()
        自身.时间线选区=None
        自身.实际时间=False
        自身.查询=''
        自身.索引=轨迹搜索索引()
        自身.索引修订=0
        自身.索引定时=None
        自身.索引已初始化=False
        自身.选中时间线下标=None
        自身.时间线记录选择=None
        自身.时间线记录焦点=None
        自身.历史尾序号=None
        自身.历史节点限额=历史页节点数
        自身.工具栏=None

    def 子组件(自身):
        '时间线与账本两个子件，份额按这一轮的快照现算'
        属性=自身.属性
        计算=自身.算这一轮(属性)
        自身.工具栏=计算.工具栏
        return (
            ('时间线',轨迹时间线,计算.时间线),
            ('账本',轨迹表,计算.账本),
        )

    def 渲染(自身):
        '工具栏、时间线与账本依次排下'
        工具栏=自身.工具栏
        子=[轨迹工具栏(工具栏)]
        子.extend(收集节点(自身.取坑('时间线')))
        子.extend(收集节点(自身.取坑('账本')))
        return div({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-conversation-composer-overlay':'',
        },*子)

    def 算这一轮(自身,属性):
        '把轨迹快照摊成工具栏、时间线与账本三份份额'
        #历史窗口按尾序号截断；巡检落在窗口外就加限额
        完整=属性['轨迹'].取快照()
        if isinstance(完整,dict) is False:
            完整=空轨迹快照
        节点列表=完整.get('eventNodes') or []
        最新序号=None if len(节点列表)==0 else 节点列表[-1].get('seq')
        if 最新序号 is not None and (自身.历史尾序号 is None or 自身._尾下标(节点列表)<0):
            自身.历史尾序号=最新序号
        固定尾=最新序号 if 自身.历史尾序号 is None else 自身.历史尾序号
        尾下标=-1 if 固定尾 is None else 自身._末个不大于(节点列表,固定尾)
        if 尾下标<0 and 最新序号 is not None:
            尾结束=len(节点列表)
        else:
            尾结束=尾下标+1
        头下标=max(0,尾结束-自身.历史节点限额)
        视图请求=属性.get('viewRequest')
        巡检=视图请求.get('focus') if isinstance(视图请求,dict) and 视图请求.get('view')=='trajectory' else None
        if 巡检 is not None:
            巡检下标=-1
            for 位,节点 in enumerate(节点列表):
                if not isinstance(节点,dict):
                    continue
                if 节点.get('kind')=='assistant':
                    for 块 in 节点.get('blocks') or []:
                        if isinstance(块,dict) and 块.get('kind')=='tool-call' and 块.get('callId')==巡检:
                            巡检下标=位
                elif 节点.get('kind')=='tool-result' and 含调用([节点],巡检):
                    巡检下标=位
            if 0<=巡检下标<头下标:
                自身.历史节点限额+=头下标-巡检下标
                头下标=max(0,尾结束-自身.历史节点限额)
        #窗口不到头时只留下这一段事件和沾边的请求
        if 头下标==0:
            检视=完整
        else:
            事件节点=list(节点列表)[头下标:]
            首序号=0 if len(事件节点)==0 else 事件节点[0].get('seq') or 0
            检视=dict(完整)
            检视['eventNodes']=事件节点
            检视['requests']=[请求 for 请求 in 完整.get('requests') or [] if 请求.get('startSeq',0)>=首序号 or (请求.get('resultSeq') or -1)>=首序号]
        会话快照=属性['会话'].读快照()
        历史加载中=会话快照.打开状态=='loading'
        更早加载中=会话快照.正在加载更早
        还有更早=头下标>0 or 会话快照.还有更早
        流式=检视.get('partial')
        定稿轮次=派生轨迹布局({
            'nodes':检视.get('eventNodes') or [],
            'eventLocations':检视.get('eventLocations'),
            'partial':None if not isinstance(流式,dict) else {'turn':流式.get('turn'),'step':流式.get('step'),'blocks':[]},
            'runningCalls':检视.get('runningCalls') or [],
            'requests':检视.get('requests') or [],
            'systemPrompts':检视.get('systemPrompts'),
            'callSchemas':检视.get('callSchemas'),
        })
        最后=最后格下标(定稿轮次)
        if not isinstance(流式,dict):
            时间线流式=None
        else:
            时间线流式={
                'turn':流式.get('turn'),
                'step':流式.get('step'),
                'blocks':[时间线块(块) for 块 in 流式.get('blocks') or []],
            }
            if 流式.get('timing') is not None:
                时间线流式['timing']=流式['timing']
        时间线轮次=追加轨迹流式布局(定稿轮次,时间线流式,最后)
        #有实测时长才允许 actual 或 duration，否则在时刻与序号之间选
        实测=属性['时长'].读快照()
        if 实测 and 自身.实际时间:
            模式='actual'
        elif 实测:
            模式='duration'
        elif 自身.实际时间:
            模式='time'
        else:
            模式='sequence'
        部分搜索=追加轨迹流式布局([],流式 if isinstance(流式,dict) else None,最后)
        搜索布局=(定稿轮次,部分搜索)
        自身._同步索引(属性['页面能力'],搜索布局)
        #搜索命中收成格下标；时间线焦点按当前选区算
        流式格=[]
        for 轮次 in 部分搜索:
            for 组 in 轮次.get('groups') or []:
                流式格.extend(组.get('cells') or [])
        命中身份=自身.索引.搜索(自身.查询)
        if 命中身份 is None:
            命中下标=None
        else:
            命中下标=set()
            for 轮次列表 in 搜索布局:
                for 轮次 in 轮次列表:
                    for 组 in 轮次.get('groups') or []:
                        for 格 in 组.get('cells') or []:
                            if 轨迹记录身份(格) in 命中身份:
                                命中下标.add(格['index'])
        焦点=None if 自身.时间线选区 is None else 轨迹时间线焦点下标(时间线轮次,自身.时间线选区,模式)
        编号=自身._请求编号(完整)
        #多于一格的轮次、以及后面跟着工具的助手，才可折叠
        可折叠轮次=[]
        for 轮次 in 时间线轮次:
            if 轮次.get('turn') is None:
                continue
            数=0
            for 组 in 轮次.get('groups') or []:
                for 格 in 组.get('cells') or []:
                    if not 格.get('requestOnly') and 格.get('kind')!='system':
                        数+=1
            if 数>1:
                可折叠轮次.append(轮次['turn'])
        全部轮次收起=len(可折叠轮次)>0 and all(回合 in 自身.收起轮次 for 回合 in 可折叠轮次)
        可折叠助手=[]
        for 轮次 in 时间线轮次:
            格子=[]
            for 组 in 轮次.get('groups') or []:
                格子.extend(组.get('cells') or [])
            for 位,格 in enumerate(格子):
                if 格.get('kind')!='message':
                    continue
                下一=格子[位+1] if 位+1<len(格子) else None
                if 下一 is not None and 下一.get('kind') in ('tool','subtool'):
                    可折叠助手.append(轨迹记录身份(格))
        全部助手收起=len(可折叠助手)>0 and all(标识 in 自身.收起助手 for 标识 in 可折叠助手)
        折行=属性.get('jsonStringWrapping')
        if isinstance(折行,dict):
            折行=dict(折行)
            折行['label']='自动换行'
        #三份份额在这一轮末尾一次交出去，并清掉一次性的记录选择
        工具栏={
            'actualDuration':实测,
            'onActualDurationChange':自身.改实测,
            'actualTime':自身.实际时间,
            'onActualTimeChange':自身.改实际时间,
            'allTurnsCollapsed':全部轮次收起,
            'onToggleAllTurns':自身.绑定切换全部轮次(可折叠轮次,全部轮次收起),
            'allAssistantsCollapsed':全部助手收起,
            'onToggleAllAssistants':自身.绑定切换全部助手(可折叠助手,全部助手收起),
            'searchQuery':自身.查询,
            'onSearchQueryChange':自身.改查询,
        }
        时间线={
            'turns':时间线轮次,
            'mode':模式,
            'range':自身.时间线选区,
            'hasEarlierRecords':还有更早,
            'onLoadEarlier':自身.加载更早回调(头下标>0),
            'selectedIndex':自身.选中时间线下标,
            'searchMatchIndexes':命中下标,
            'onRangeChange':自身.改选区,
            'onRecordSelect':自身.选记录,
            'onRecordFocus':自身.聚焦记录,
        }
        账本={
            'stringWrapping':折行,
            'requestNumbers':编号,
            'turns':时间线轮次,
            'streamingCells':流式格,
            'timelineFocusIndexes':焦点,
            'searchMatchIndexes':命中下标,
            'onSelectedIndexChange':自身.选中变化,
            'onRecordSelect':自身.绑定记录被选(焦点),
            'recordSelection':自身.时间线记录选择,
            'recordFocus':自身.时间线记录焦点,
            'historyLoading':历史加载中,
            'olderHistoryLoading':更早加载中,
            'historyStartSeq':0 if len(检视.get('eventNodes') or [])==0 else (检视['eventNodes'][0].get('seq') or 0),
            'hasOlderRecords':还有更早,
            'onLoadOlder':自身.加载更早回调(头下标>0),
            'onClearSelection':自身.清选区,
            'collapsedTurns':自身.收起轮次,
            'onToggleTurn':自身.绑定切换轮次,
            'collapsedAssistants':自身.收起助手,
            'onToggleAssistant':自身.绑定切换助手,
            'inspectCallId':巡检,
            'onInspectApplied':属性.get('completeViewRequest'),
        }
        自身.时间线记录选择=None
        自身.时间线记录焦点=None
        return 轨迹一轮(工具栏=工具栏,时间线=时间线,账本=账本)

    def 改实测(自身,下一):
        '写入实测时长并清掉时间线选区'
        自身.时间线选区=None
        自身.属性['时长'].设(下一)
        自身.刷新()

    def 改实际时间(自身,下一):
        '在完整时间和压缩空闲之间切换'
        自身.实际时间=下一
        自身.时间线选区=None
        自身.刷新()

    def 改查询(自身,文本):
        '更新账本搜索'
        自身.查询=文本 or ''
        自身.刷新()

    def 改选区(自身,区间):
        '时间线选区'
        自身.时间线选区=区间
        自身.刷新()

    def 选记录(自身,下标):
        '点时间线块时清掉选区并选中记录'
        自身.时间线选区=None
        自身.时间线记录选择={'index':下标}
        自身.选中时间线下标=下标
        自身.刷新()

    def 聚焦记录(自身,下标):
        '点空白时把最近记录交给账本'
        自身.时间线记录焦点={'index':下标}
        自身.刷新()

    def 选中变化(自身,下标):
        '账本选中写回时间线'
        自身.选中时间线下标=下标

    def 绑定记录被选(自身,焦点):
        '选中记录若不在时间线焦点里就清掉选区'
        def 记录被选(下标):
            '账本的记录被选时对齐时间线选区'
            if 焦点 is not None and 下标 not in 焦点:
                自身.时间线选区=None
        return 记录被选

    def 清选区(自身):
        '关掉详情时清掉时间线选区'
        自身.时间线选区=None

    def 绑定切换轮次(自身,回合):
        '展开或收起一轮'
        def 切换():
            '记下这一轮的展开态再刷新'
            if 回合 in 自身.收起轮次:
                自身.收起轮次.discard(回合)
            else:
                自身.收起轮次.add(回合)
            自身.刷新()
        return 切换

    def 绑定切换助手(自身,标识):
        '展开或收起一个助手下的调用'
        def 切换():
            '记下这个助手的展开态再刷新'
            if 标识 in 自身.收起助手:
                自身.收起助手.discard(标识)
            else:
                自身.收起助手.add(标识)
            自身.刷新()
        return 切换

    def 绑定切换全部轮次(自身,可折叠轮次,全部轮次收起):
        '一次收起或展开每一个可折叠轮次'
        def 切换():
            '按全部轮次收起这一位的反面写'
            if 全部轮次收起:
                for 回合 in 可折叠轮次:
                    自身.收起轮次.discard(回合)
            else:
                for 回合 in 可折叠轮次:
                    自身.收起轮次.add(回合)
            自身.刷新()
        return 切换

    def 绑定切换全部助手(自身,可折叠助手,全部助手收起):
        '一次收起或展开每一个可折叠助手'
        def 切换():
            '按全部助手收起这一位的反面写'
            if 全部助手收起:
                for 标识 in 可折叠助手:
                    自身.收起助手.discard(标识)
            else:
                for 标识 in 可折叠助手:
                    自身.收起助手.add(标识)
            自身.刷新()
        return 切换

    def 拆除(自身):
        '先停搜索节流，再走基类'
        if 自身.索引定时 is not None:
            自身.索引定时()
            自身.索引定时=None
        super().拆除()
