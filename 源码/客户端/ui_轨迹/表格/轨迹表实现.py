'轨迹账本：把轮次摊成行，连同可选的详情侧栏一次画出'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,元素,span,table,tbody,td,tr
lazy from ...ui_基础界面组件 import 状态点标记#加载中的点
lazy from ...ui_基础界面组件 import 组件
lazy from ..支撑.轨迹记录 import 账本记录,请求行
lazy from .轨迹表工具 import 轨迹表规格,记录索引,记录折叠
lazy from .轨迹表行 import 账本行构造
lazy from .轨迹表详情 import 账本态,详情侧栏,详情构造
lazy from .样式_轨迹表 import 样式模块,所有样式

__all__=['轨迹表','账本态','状态行','更早历史行','账本表','样式模块','所有样式']

轨迹变了='conversation/session-changed'#对话绑定广播
会话变了='session/view-invalidated'#界面会话广播
时长变了='trajectory/duration-changed'#实际时长存储广播


class 状态行(span):
    '状态点加一句说明。忙的时候点在文字前'
    def __init__(自身,文字:str,忙:object,类名:str|None=None):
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
    def __init__(自身,标签:str,忙:object,可加载:bool,按下:可调用):
        '只记这一行的参数，结构留到构建时算'
        自身.标签=标签
        自身.忙=忙
        自身.可加载=可加载
        自身.按下=按下
        super().__init__({})

    def 构建(自身)->object:
        '忙时才加状态点，结构在这里算'
        钮属性={
            'type':'button',
            'class':'historyLoadButton',
            'data-dsh-css':样式模块,
            'aria-label':自身.标签,
            '被点击时':自身.按下,
            'disabled':'' if 自身.忙 or 自身.可加载 is False else None,
        }
        return tr(
            {'class':'historyLoadRow','data-dsh-css':样式模块,'data-history-load':''},
            td({'colSpan':2},button(钮属性,状态行(自身.标签,自身.忙))),
        )


class 账本表(table):
    '轨迹账本表。就绪标记由表自己带'
    def __init__(自身,就绪:bool,行列表:list):
        super().__init__({
            'class':'table','data-dsh-css':样式模块,
            'data-scroll-ready':'true' if 就绪 else None,
        },tbody({},*行列表))


class 轨迹表(组件):
    '行是描述，Markdown 与 JSON 按子组件交渲染器'
    __样式表__=所有样式
    必需份额=('turns',)
    __监听事件__=(轨迹变了,会话变了,时长变了)#父级只换份额，数据到了本件自己重算

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存本地检查器状态，节点全由渲染算出'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.态=账本态()
        自身.已应用选择=None
        自身.已应用巡检=None

    def 子组件(自身)->tuple:
        '详情正文。标识带上选中的记录或请求与当前标签。点名在这里吃，渲染只读'
        属性=自身.属性
        全部=自身.展平(属性)
        自身.吃定位(属性,全部)
        选中,请求=自身.找选中(属性,全部)
        if 选中 is None and 请求 is None:
            return ()
        return 详情构造.正文声明(自身.态,选中,请求)

    def 渲染(自身)->object:
        '这一轮的表板与详情'
        属性=自身.属性
        全部=自身.展平(属性)
        选中,请求=自身.找选中(属性,全部)
        return 自身.计算账本(属性,全部,选中,请求)

    @staticmethod
    def 展平(属性:dict)->tuple:
        '展平后的记录。流式格已在布局阶段并进轮次，这里不再替换'
        return 记录索引.展平(属性.get('turns') or ())

    def 找选中(自身,属性:dict,全部:tuple)->tuple:
        '按身份在展平后的记录里找回选中的那一条与那次请求'
        选中=None
        请求=None
        if 自身.态.选中身份 is not None:
            for 记录 in 全部:
                if 记录.格.记录身份()==自身.态.选中身份:
                    选中=记录
                    break
        if 自身.态.选中请求 is not None:
            for 行 in 属性.get('requestNumbers') or ():
                if 行.身份==自身.态.选中请求.身份:
                    请求=行
                    break
        return 选中,请求

    def 计算账本(自身,属性:dict,全部:tuple,选中:账本记录|None,请求:请求行|None)->object:
        '行按这一轮的快照摊开，详情接在表板之后'
        #先按搜索或收起摊开记录，超阈值只画前面一截
        请求组=set(行.组键 for 行 in 属性.get('requestNumbers') or ())
        边界=记录索引.请求边界(全部,请求组)
        编号=记录索引.请求编号(属性.get('requestNumbers') or ())
        命中=属性.get('searchMatchIndexes')
        if 命中 is not None:
            记录列表=记录索引.过滤(全部,命中)
        else:
            收起轮=属性.get('collapsedTurns') or set()
            记录列表=全部 if len(收起轮)==0 else 记录折叠.轮次(全部,收起轮,请求组)
            收起助=属性.get('collapsedAssistants') or set()
            if len(收起助)>0:
                记录列表=记录折叠.助手(记录列表,收起助)
        画出=记录列表
        if len(记录列表)>轨迹表规格.虚拟化:
            画出=记录列表[:轨迹表规格.虚拟化]

        #顶部加载条和更早按钮单独占位
        板子=[]
        if 属性.get('historyLoading'):
            板子.append(div(
                {'class':'historyLoading','data-dsh-css':样式模块,'role':'status','aria-live':'polite'},
                状态行('正在加载轨迹…',True,'historyLoadingBar'),
            ))
        行列表=[]
        if 属性.get('hasOlderRecords'):
            行列表.append(自身.更早行(属性))

        #可见记录逐条画成账本行
        游程=记录索引.边界游程(记录列表,请求组)
        for 记录 in 画出:
            行列表.append(账本行构造.新建(记录,边界,编号,游程,属性,选中,自身.态,自身.刷新))
        根子=[div(
            {'class':'tablePane','data-dsh-css':样式模块,'data-trajectory-scroll':'','滚动中时':自身.滚动处理(属性)},
            *板子,
            账本表(not 属性.get('historyLoading'),行列表),
        )]
        if 选中 is not None or 请求 is not None:
            根子.append(详情侧栏(自身.态,选中,请求,属性,自身.取坑,自身.刷新))
        return div({'class':'split','data-dsh-css':样式模块},*根子)

    @staticmethod
    def 要更早(属性:dict):
        '向宿主再要一页。调用是同步的'
        if callable(属性.get('onLoadOlder')):
            属性['onLoadOlder']()

    @staticmethod
    def 更早行(属性:dict)->更早历史行:
        '表格顶部那一行更早历史按钮'
        忙=属性.get('olderHistoryLoading')
        更早文='正在加载更早的历史…' if 忙 else '加载更早的历史'

        def 点击_更早按钮(_事件:object):
            '按钮加载更早，不要求已经滚到顶'
            轨迹表.要更早(属性)
        return 更早历史行(更早文,忙,callable(属性.get('onLoadOlder')),点击_更早按钮)

    @staticmethod
    def 滚动处理(属性:dict)->可调用:
        '靠近顶部就加载更早历史。滚动位置只读不写'
        def 滚动(事件:object):
            '表板滚动'
            顶=事件.currentTarget.scrollTop or 0
            if 属性.get('hasOlderRecords') and not 属性.get('olderHistoryLoading') and 顶<=轨迹表规格.更早加载:
                轨迹表.要更早(属性)
        return 滚动

    def 吃定位(自身,属性:dict,全部:tuple):
        '外部点名一条记录或一次调用时，把它设成选中。同一份点名只吃一次'
        选择=属性.get('recordSelection')
        if isinstance(选择,dict) and 选择 is not 自身.已应用选择:
            自身.已应用选择=选择
            for 记录 in 全部:
                if 记录.格.序号==选择.get('index'):
                    自身.态.打开记录(记录)
                    break
        巡检=属性.get('inspectCallId')
        if 巡检 is not None and 巡检!=自身.已应用巡检:
            自身.已应用巡检=巡检
            for 记录 in 全部:
                if 记录.格.调用标识==巡检:
                    自身.态.打开记录(记录)
                    自身.态.活动标签='overview'
                    if callable(属性.get('onInspectApplied')):
                        属性['onInspectApplied']()
                    break
