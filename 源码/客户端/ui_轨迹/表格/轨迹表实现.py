'轨迹账本：把轮次摊成行，连同可选的详情侧栏一次画出'
from pywebbridge.元素 import button,div,元素,span,table,tbody,td,tr
from ...ui_基础界面组件 import 状态点标记#加载中的点
from ...ui_基础界面组件 import 组件
from ..支撑.轨迹记录 import 轨迹记录身份
from .轨迹表工具 import (
    更早加载阈值,展平记录,折叠助手记录,折叠轮次记录,索引边界游程,索引请求边界,
    索引请求编号,请求键,请求身份,过滤记录,虚拟化阈值,
)
from .轨迹表行 import 新建账本行
from .轨迹表详情 import 账本态,详情侧栏,计算详情正文声明
from .样式_轨迹表 import 样式模块,所有样式

__all__=['轨迹表','账本态','状态行','更早历史行','账本表','样式模块','所有样式']

轨迹变了='conversation/session-changed'#对话绑定广播
会话变了='session/view-invalidated'#界面会话广播
时长变了='trajectory/duration-changed'#实际时长存储广播


class 状态行(span):
    '状态点加一句说明。忙的时候点在文字前'
    def __init__(自身,文字,忙,类名=None):
        属性={'aria-hidden':'true'}
        if 类名 is not None:
            属性['class']=类名
            属性['data-dsh-css']=样式模块
        子=[]
        if 忙:
            子.append(状态点标记(状态='ongoing'))
        子.append(文字)
        super().__init__(属性,*子)


class 更早历史行(元素):
    '表格顶部「加载更早」那一行。忙时在文字前加状态点，按钮禁用'
    def __init__(自身,标签,忙,可加载,按下):
        '只记这一行的参数，结构留到构建时算'
        自身.标签=标签
        自身.忙=忙
        自身.可加载=可加载
        自身.按下=按下
        super().__init__({})

    def 构建(自身):
        '忙时才加状态点，结构在这里算'
        钮属性={
            'type':'button',
            'class':'historyLoadButton',
            'data-dsh-css':样式模块,
            'aria-label':自身.标签,
            '被点击时':自身.按下,
        }
        if 自身.忙 or 自身.可加载 is False:
            钮属性['disabled']=''
        return tr(
            {'class':'historyLoadRow','data-dsh-css':样式模块,'data-history-load':''},
            td({'colSpan':2},button(钮属性,状态行(自身.标签,自身.忙))),
        )


class 账本表(table):
    '轨迹账本表。就绪标记由表自己带'
    def __init__(自身,就绪,行列表):
        super().__init__({
            'class':'table','data-dsh-css':样式模块,
            'data-scroll-ready':'true' if 就绪 else None,
        },tbody({},*行列表))


def 要更早(属性):
    '向宿主再要一页。调用是同步的'
    if callable(属性.get('onLoadOlder')):
        属性['onLoadOlder']()


class 轨迹表(组件):
    '行是描述，Markdown 与 JSON 按子组件交渲染器'
    __样式表__=所有样式
    必需份额=('turns',)
    __监听事件__=(轨迹变了,会话变了,时长变了)#父级只换份额，数据到了本件自己重算

    def __init__(自身,属性=None,**关键字参数):
        '只存本地检查器状态，节点全由渲染算出'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.态=账本态()
        自身.已应用选择=None
        自身.已应用巡检=None

    def 子组件(自身):
        '详情正文。标识带上选中的记录或请求与当前标签。点名在这里吃，渲染只读'
        属性=自身.属性
        全部,当前=自身.读一遍(属性)
        自身.吃定位(属性,全部,当前)
        选中,请求=自身.找选中(属性,全部)
        if 选中 is None and 请求 is None:
            return ()
        return 计算详情正文声明(自身.态,选中,请求)

    def 渲染(自身):
        '这一轮的表板与详情'
        属性=自身.属性
        全部,当前=自身.读一遍(属性)
        选中,请求=自身.找选中(属性,全部)
        return 自身.计算账本(属性,全部,当前,选中,请求)

    def 读一遍(自身,属性):
        '展平后的记录与把结构格换成流式格的那一层'
        全部=展平记录(属性.get('turns') or [])
        流式表={}
        for 格 in 属性.get('streamingCells') or []:
            流式表[格.get('index')]=格

        def 当前(记录):
            '用流式格替换同下标的结构格'
            格=流式表.get(记录['cell'].get('index'))
            if 格 is None:
                return 记录
            拷贝=dict(记录)
            拷贝['cell']=格
            return 拷贝
        return 全部,当前

    def 找选中(自身,属性,全部):
        '按身份在展平后的记录里找回选中的那一条与那次请求'
        选中=None
        请求=None
        if 自身.态.选中身份 is not None:
            for 记录 in 全部:
                if 轨迹记录身份(记录['cell'])==自身.态.选中身份:
                    选中=记录
                    break
        if 自身.态.选中请求 is not None:
            for 项 in 属性.get('requestNumbers') or []:
                if 请求身份(项)==自身.态.选中请求.get('identity'):
                    请求=项
                    break
        return 选中,请求

    def 计算账本(自身,属性,全部,当前,选中,请求):
        '行按这一轮的快照摊开，详情接在表板之后'
        #先按搜索或收起摊开记录，超阈值只画前面一截
        请求组=set(请求键(项.get('turn'),项.get('group')) for 项 in 属性.get('requestNumbers') or [])
        边界=索引请求边界(全部,请求组)
        编号=索引请求编号(属性.get('requestNumbers'))
        命中=属性.get('searchMatchIndexes')
        if 命中 is not None:
            记录列表=过滤记录(全部,命中)
        else:
            收起轮=属性.get('collapsedTurns') or set()
            记录列表=全部 if len(收起轮)==0 else 折叠轮次记录(全部,收起轮,请求组)
            收起助=属性.get('collapsedAssistants') or set()
            if len(收起助)>0:
                记录列表=折叠助手记录(记录列表,收起助)
        画出=记录列表
        if len(记录列表)>虚拟化阈值:
            画出=记录列表[:虚拟化阈值]

        #顶部加载条和更早按钮单独占位
        选中格=None
        if 选中 is not None:
            选中格=当前(选中)
        板子=[]
        if 属性.get('historyLoading'):
            板子.append(div(
                {'class':'historyLoading','data-dsh-css':样式模块,'role':'status','aria-live':'polite'},
                状态行('正在加载轨迹…',True,'historyLoadingBar'),
            ))
        行列表=[]
        if 属性.get('hasOlderRecords'):
            忙=属性.get('olderHistoryLoading')

            def 点击_更早按钮(_事件):
                '按钮加载更早，不要求已经滚到顶'
                要更早(属性)
            更早文='正在加载更早的历史…' if 忙 else '加载更早的历史'
            行列表.append(更早历史行(更早文,忙,callable(属性.get('onLoadOlder')),点击_更早按钮))

        #可见记录逐条画成账本行
        游程=索引边界游程(记录列表,请求组)
        for 记录 in 画出:
            行列表.append(新建账本行(当前(记录),全部,边界,编号,游程,属性,选中格,自身.态,自身.刷新))

        #靠近顶部再要更早历史，有选中才接详情
        def 滚动(事件):
            '靠近顶部就加载更早历史。滚动位置只读不写'
            顶=事件.currentTarget.scrollTop or 0
            if 属性.get('hasOlderRecords') and not 属性.get('olderHistoryLoading') and 顶<=更早加载阈值:
                要更早(属性)
        根子=[div(
            {'class':'tablePane','data-dsh-css':样式模块,'data-trajectory-scroll':'','滚动中时':滚动},
            *板子,
            账本表(not 属性.get('historyLoading'),行列表),
        )]
        if 选中格 is not None or 请求 is not None:
            根子.append(详情侧栏(自身.态,选中格,请求,属性,自身.取坑,自身.刷新))
        return div({'class':'split','data-dsh-css':样式模块},*根子)

    def 吃定位(自身,属性,全部,当前):
        '外部点名一条记录或一次调用时，把它设成选中。同一份点名只吃一次'
        选择=属性.get('recordSelection')
        if isinstance(选择,dict) and 选择 is not 自身.已应用选择:
            自身.已应用选择=选择
            for 记录 in 全部:
                if 记录['cell'].get('index')==选择.get('index'):
                    自身.态.打开记录(当前(记录))
                    break
        巡检=属性.get('inspectCallId')
        if 巡检 is not None and 巡检!=自身.已应用巡检:
            自身.已应用巡检=巡检
            for 记录 in 全部:
                if 记录['cell'].get('callId')==巡检:
                    自身.态.打开记录(当前(记录))
                    自身.态.活动标签='overview'
                    if callable(属性.get('onInspectApplied')):
                        属性['onInspectApplied']()
                    break
