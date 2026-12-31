'跨会话的自动化任务页。这里不建任务，新建会去开一条会话'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,h1,h2,li,section,span,time,ul,元素
lazy from ...ui_基础界面组件 import 按钮
lazy from ...ui_基础界面组件 import 受控输入规格,受控输入
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 输入样式模块
lazy from ..选择器.目录反馈 import 目录反馈,空态块
lazy from .任务详情面板 import 任务详情
lazy from .任务详情控制器 import 任务详情控制器
lazy from ..选择器.相对时钟 import 现在毫秒,安装相对时钟
lazy from ..日程.日程格式 import 日程格式工具,日程记录
lazy from ....工具.时间 import 瞬间工具,时区工具
lazy from .任务管理图标 import 时钟图标
lazy from ..选择器.目录源 import 目录变了,目录快照
lazy from ..样式_任务管理页 import 样式模块,所有样式

__all__=['任务管理页','样式模块','所有样式']


class 元数据(span):
    '行摘要里的一段。相邻段之间的间隔符在样式里'
    def __init__(自身,*子节点:object):
        '样式类与任务页同一份模块'
        super().__init__({'class':'metadata','data-dsh-css':样式模块},*子节点)


class 任务管理页(组件):
    '搜索、状态筛选，旁边是选中任务的详情'
    __样式表__=所有样式
    必需份额=('目录源',)
    __监听事件__=(目录变了,)#目录变了就刷新

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存本地筛选与选中'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.搜索=''
        自身.筛选='all'
        自身.选中=None
        自身.控制=任务详情控制器()
        自身.现在=None
        自身.停时钟=None
        自身.本轮任务=None#子组件 先跑，渲染 读这一份，免得同一轮算两遍快照

    def 渲染(自身)->元素:
        '这一轮的列表与详情。时钟第一次渲染时装一次'
        自身.走时钟()
        属性=自身.属性
        目录=属性['目录源'].读快照()
        行=自身.筛行(目录.记录表,自身.搜索)
        选中任务=自身.本轮任务
        系统=时区工具.本机时区名()
        页子=[自身.计算列表(属性,目录,行,选中任务,系统)]
        详情坑=自身.取坑('详情')
        if 选中任务 is not None and 详情坑 is not None:
            页子.append(详情坑)
        return section({
            'class':'page hasDetails' if 选中任务 is not None else 'page',
            'data-dsh-css':样式模块,
            'aria-label':'自动化任务',
            'data-testid':'task-manager-page',
        },*页子)

    def 子组件(自身)->tuple:
        '选中任务时才有详情。目录已经答完却找不到这一条，就把选中清掉'
        属性=自身.属性
        目录=属性['目录源'].读快照()
        快照=自身.控制.快照(属性,目录,自身.选中)
        if 快照.任务 is None and 目录.状态=='ready':
            自身.选中=None
            快照=自身.控制.快照(属性,目录,None)
        自身.本轮任务=快照.任务
        if 自身.本轮任务 is None:
            return ()
        详情属性=dict(快照.属性)
        详情属性['task']=自身.本轮任务
        详情属性['authoritative']=快照.记录 is not None
        详情属性['onDeleted']=自身.关掉
        详情属性['onClose']=自身.关掉
        return (('详情',任务详情,详情属性),)

    def 走时钟(自身):
        '距离要跟着走。时钟只装一次，拆除时停'
        if 自身.现在 is None:
            自身.现在=现在毫秒()
        if 自身.停时钟 is not None:
            return
        def 到点():
            '列表上的距离跟着走'
            自身.现在=现在毫秒()
            自身.刷新()
        自身.停时钟=安装相对时钟(到点)

    def 筛行(自身,记录表:tuple,查询原:str)->list:
        '按状态与搜索词挑行，再按计划时间排序。解析不出的排到最后'
        查询=查询原.strip().lower()
        行=[]
        for 项 in 记录表:
            if 自身.筛选!='all' and 项.状态!=自身.筛选:
                continue
            名=项.标题.lower()
            指令=项.正文.lower()
            会话标识='' if 项.会话标识 is None else 项.会话标识.lower()
            if 查询 and 查询 not in 名 and 查询 not in 指令 and 查询 not in 会话标识:
                continue
            行.append(项)

        def 时间键(项:日程记录)->float:
            '按计划时间排序'
            毫秒=瞬间工具.解析瞬间(项.计划于)
            return float('inf') if 毫秒 is None else 毫秒

        行.sort(key=时间键)
        return 行

    def 计算列表(自身,属性:dict,目录:目录快照,行:list,选中任务:日程记录|None,系统:str)->div:
        '页头、筛选、搜索、状态块与条目，整块列表列'
        #三档状态筛；搜索非空时多一颗清空
        筛子=[]
        for 值,文 in (('all','全部'),('active','已开启'),('inactive','已结束')):
            筛子.append(button({
                'type':'button',
                'class':'filterTab filterTabActive' if 自身.筛选==值 else 'filterTab',
                'data-dsh-css':样式模块,
                'aria-pressed':'true' if 自身.筛选==值 else 'false',
                '被点击时':自身.绑筛选(值),
            },文))
        搜子=[div({'class':'输入','data-dsh-css':输入样式模块},
            受控输入(受控输入规格(
                文本=自身.搜索,
                类名='输入框',
                占位='搜索自动化任务',
                无障碍名='搜索任务',
                附加属性={'data-dsh-css':输入样式模块},
            ),受控输入.交给变更文本(自身.改搜索)))]
        if 自身.搜索!='':
            搜子.append(span({'class':'searchClear','data-dsh-css':样式模块},
                按钮('清空搜索',尺寸='sm',按下=自身.清搜索,无障碍名='清空搜索')))
        #空列表按已结束、全空、无匹配分三句，否则铺任务行
        表子=[]
        if 选中任务 is None:
            表子.append(目录反馈(目录.状态,len(行)>0,属性.get('onRetry')))
        if 目录.状态=='ready' and len(行)==0:
            if 自身.筛选=='inactive' and 自身.搜索.strip()=='':
                空文='没有已结束的自动化任务'
            elif len(目录.记录表)==0:
                空文='还没有自动化任务，在会话中创建的任务会显示在这里'
            else:
                空文='没有匹配的自动化任务'
            表子.append(空态块(
                时钟图标(24),
                h2({},空文),
                span({'class':'emptyAction','data-dsh-css':样式模块},
                    按钮('新建自动化任务',变体='outline',按下=属性.get('onNewTask'))),
            ))
        条列=[]
        for 项 in 行:
            条列.append(li({},自身.计算行(项,系统)))
        表子.append(ul({
            'class':'listRows',
            'data-dsh-css':样式模块,
            'aria-label':'任务列表',
        },*条列))
        return div({'class':'listPane','data-dsh-css':样式模块},
            div({'class':'pageScroll','data-dsh-css':样式模块},
                div({'class':'pageContent','data-dsh-css':样式模块},
                    div({'class':'pageHeading','data-dsh-css':样式模块},
                        h1({'tabIndex':-1},'自动化任务'),
                        span({'class':'newButton','data-dsh-css':样式模块},
                            按钮('新建',变体='primary',尺寸='sm',按下=属性.get('onNewTask'))),
                    ),
                    div({
                        'class':'filterTabs',
                        'data-dsh-css':样式模块,
                        'role':'group',
                        'aria-label':'任务状态',
                    },*筛子),
                    div({'class':'searchField','data-dsh-css':样式模块},*搜子),
                    div({'class':'list','data-dsh-css':样式模块},*表子),
                ),
            ),
        )

    def 计算行(自身,任务:日程记录,系统:str)->button:
        '一条任务行。激活的行多带下次运行的绝对与相对时刻'
        #选中与已结束改行类；进行中再带下次运行
        类名='row'
        if 自身.选中==任务.标识:
            类名=类名+' selectedRow'
        if 任务.状态=='inactive':
            类名=类名+' endedRow'
        摘子=[]
        if 任务.状态=='inactive':
            摘子.append(元数据('已结束'))
        摘子.append(元数据(任务.频率文本(系统)))
        if 任务.状态=='active':
            两段=日程格式工具.下次运行两段(任务.计划于,自身.现在)
            摘子.append(元数据(
                '下次计划时间：',
                time({'dateTime':任务.计划于},两段.绝对),
                ' ',
                span({'class':'nextRunRelative','data-dsh-css':样式模块},两段.相对),
            ))
        return button({
            'type':'button',
            'class':类名,
            'data-dsh-css':样式模块,
            'aria-label':任务.标题,
            '被点击时':自身.绑打开行(任务.标识),
        },
            时钟图标(16),
            span({'class':'rowContent','data-dsh-css':样式模块},
                span({'class':'rowTitle','data-dsh-css':样式模块},任务.标题),
                span({'class':'rowSummary','data-dsh-css':样式模块},*摘子),
            ),
        )

    def 绑筛选(自身,筛选值:str)->可调用:
        '每一颗筛子配一个只认自己值的回调'
        def 点击_筛选按钮(事件:object|None=None):
            '换状态筛选'
            自身.筛选=筛选值
            自身.刷新()
        return 点击_筛选按钮

    def 绑打开行(自身,标识:str)->可调用:
        '每一行配一个只认自己标识的回调'
        def 点击_行(事件:object|None=None):
            '打开这一条的详情'
            自身.选中=标识
            自身.控制.设页('rule')
            自身.刷新()
        return 点击_行

    def 改搜索(自身,搜索词:str):
        '按名字、指令或会话过滤'
        自身.搜索=搜索词
        自身.刷新()

    def 清搜索(自身,事件:object|None=None):
        '清掉搜索'
        自身.搜索=''
        自身.刷新()

    def 关掉(自身):
        '回到列表'
        自身.选中=None
        自身.刷新()

    def 拆除(自身):
        '卸下定时器'
        if callable(自身.停时钟):
            自身.停时钟()
            自身.停时钟=None
        super().拆除()
