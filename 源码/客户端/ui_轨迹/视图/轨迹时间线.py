'时间线的图盒：车道标签、轨道、记录条与手势'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,section,span
lazy from ...ui_基础界面组件 import 组件
lazy from .时间线 import 时间线投影
lazy from .时间线手势 import 时间线手势
lazy from .时间线辅助 import 时间线区间工具,时间线提示,时间线明细,车道标签,更早历史按钮
lazy from .样式_轨迹时间线 import 样式模块,所有样式
if 仅类型检查:
    from .时间线 import 时间线模型,时间线跨度
    from .时间线辅助 import 时间区间

__all__=['轨迹时间线','样式模块','所有样式']

轨迹变了='conversation/session-changed'#对话绑定广播
会话变了='session/view-invalidated'#界面会话广播
时长变了='trajectory/duration-changed'#实际时长存储广播


class 时间线选区盒(div):
    '拖选或已选区间的一层。选区与边线各用一个'
    def __init__(自身,类名:str,起:object,止:object,拖拽中:object):
        super().__init__({
            'class':类名,'data-dsh-css':样式模块,'aria-hidden':'true',
            'data-dragging':'true' if 拖拽中 else None,
        },样式={
            '--trajectory-selection-left':str(起*100)+'%',
            '--trajectory-selection-width':str((止-起)*100)+'%',
        })


class 时间线界标(span):
    '一条轮次边界。每个落在视口里的轮次各一个'
    def __init__(自身,轮:object,位置:str):
        super().__init__({
            'class':'turnBoundary',
            'data-dsh-css':样式模块,
            'data-turn':str(轮),
        },样式={'--trajectory-turn-left':位置})


class 时间线域层(div):
    '与记录道共用同一份域样式和动画标记的一层。边界层与记录道各一个'
    def __init__(自身,属性:dict,子:list,域样式:dict,动画:object):
        super().__init__({**属性,'data-animate-viewport':'true' if 动画 else None},*子,样式=域样式)


class 时间线渲染:
    '把这一轮的模型算成轨道与记录条。0 次远程调用'
    @staticmethod
    def 视口(自身,模型:时间线模型|None)->tuple:
        '越界的视口当场清掉，返回这一轮的域起、域长与全长'
        全长=max(1,(0 if 模型 is None else 模型.终点)-(0 if 模型 is None else 模型.起点))
        视口长=全长 if 自身.视口 is None else min(全长,max(1,自身.视口.终点-自身.视口.起点))
        if 模型 is None or 自身.视口 is None:
            视口起=0 if 模型 is None else 模型.起点
        else:
            视口起=min(max(自身.视口.起点,模型.起点),模型.终点-视口长)
        域长=全长 if 自身.视口 is None else 视口长
        域起=0 if 模型 is None else (模型.起点 if 自身.视口 is None else 视口起)
        return 域起,域长,全长

    @staticmethod
    def 域样式(模型:时间线模型,域起:object,域长:object,全长:object)->dict:
        '轨道与记录道共用的域变换'
        return {
            '--trajectory-domain-left':str(-(域起-模型.起点)/域长*100)+'%',
            '--trajectory-domain-width':str(全长/域长*100)+'%',
        }

    @staticmethod
    def 明细表(轮次列:tuple)->dict:
        '格序号到提示明细'
        表={}
        for 轮 in 轮次列:
            for 格 in 轮.格列():
                表[格.序号]=时间线明细.记录(格)
        return 表

    @staticmethod
    def 条(跨度:时间线跨度,域起:object,域长:object,全长:object,模型:时间线模型,选中:object,搜索:set|None,活动:时间区间|None,明细表:dict,记指针:可调用)->tuple|None:
        '一条记录条的属性与样式。不在视口且非选中时不画'
        if 跨度.下标!=选中 and not (跨度.终点>=域起 and 跨度.起点<=域起+域长):
            return None
        左=(跨度.起点-模型.起点)/全长
        宽=(跨度.终点-跨度.起点)/全长
        明细=明细表.get(跨度.下标) or {}
        首比=None
        if 明细.get('ttftMs') is not None and 明细.get('decodingMs') is not None and 明细['ttftMs']+明细['decodingMs']>0:
            首比=明细['ttftMs']/(明细['ttftMs']+明细['decodingMs'])
        条属性={
            'aria-hidden':'true',
            'class':'span',
            'data-dsh-css':样式模块,
            'data-timeline-span':跨度.种类,
            'title':时间线提示.文字(跨度.种类,明细),
            '指针按下时':记指针,
            '指针移动时':记指针,
            '指针松开时':记指针,
            'data-assistant-timing':'true' if 首比 is not None else None,
            'data-error':'true' if 跨度.出错 else None,
            'data-equal-duration':None,
            'data-current':'true' if 跨度.下标==选中 else None,
            'data-hovered':None,
            'data-search-match':None if 搜索 is None else ('true' if 跨度.下标 in 搜索 else 'false'),
            'data-selected':None if 活动 is None else ('true' if 跨度.起点<=活动.终点 and 跨度.终点>=活动.起点 else 'false'),
        }
        条样式={
            '--trajectory-span-left':str(左*100)+'%',
            '--trajectory-span-width':str(宽*100)+'%',
            '--trajectory-span-gap':'min('+str(宽*100*0.08)+'%, 1px)',
            '--trajectory-span-lane':str(跨度.车道),
        }
        if 首比 is not None:
            条样式['--trajectory-assistant-ttft']=str(首比*100)+'%'
        return 条属性,条样式


class 轨迹时间线(时间线手势,组件):
    'Escape 清空选区'
    __样式表__=所有样式
    需要页面能力=True#手势监听与元素矩形都走这一页的窄门面
    __监听事件__=(轨迹变了,会话变了,时长变了)#父级只换份额，数据到了本件自己重算

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存份额与手势状态，节点全由渲染算出'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.草稿=None
        自身.悬停=None
        自身.加载更早中=False
        自身.平移中=False
        自身.视口=None
        自身.动画视口=False
        自身.拖动=None
        自身.平移=None
        自身.手势域=None#根上的滚轮监听只挂一次，每次更新把当前模型记在这里
        自身.手势属性=None
        自身.手势模型=None
        自身.手势域起=0
        自身.手势域长=0
        自身.手势最小选区=0
        自身.指针记录=None#记录条上的按下监听写，轨道的同一次事件读
        自身.手势监听=[]#按下期间挂上的页面监听，松开或取消时摘掉
        自身.拆手势=None

    def 渲染(自身)->object:
        '总览的图盒：车道标签与轨道'
        属性=自身.属性
        轮次=属性.get('turns') or ()
        模式=属性.get('mode') or 'sequence'
        选区=属性.get('range')
        模型=时间线投影.派生(轮次,模式)
        if 模型 is not None and 选区 is not None and (选区.终点<模型.起点 or 选区.起点>模型.终点):
            if callable(属性.get('onRangeChange')):
                属性['onRangeChange'](None)
            选区=None
        if 模型 is not None and 自身.视口 is not None and (自身.视口.终点<模型.起点 or 自身.视口.起点>模型.终点):
            自身.视口=None
        域起,域长,全长=时间线渲染.视口(自身,模型)
        if 模型 is None:
            return 自身.空轨道(属性)
        return 自身.有模型轨道(属性,轮次,模式,选区,模型,域起,域长,全长)

    def 空轨道(自身,属性:dict)->object:
        '没有模型就只放空文案，有更早历史再加省略钮'
        自身.手势域=None#没有模型时滚轮不做事
        空子=[span({'class':'empty','data-dsh-css':样式模块},'无计时数据')]
        if 属性.get('hasEarlierRecords'):
            空子.append(自身.边界块(False))
        轨=div(
            {'class':'track','data-dsh-css':样式模块,'data-timeline-track':''},
            *空子,
        )
        return section({
            'class':'root',
            'data-dsh-css':样式模块,
            'aria-label':'轨迹时间线',
            '滚轮滚动时':自身.滚轮,
        },div({'class':'plot','data-dsh-css':样式模块},车道标签(),轨))

    def 有模型轨道(自身,属性:dict,轮次:tuple,模式:str,选区:时间区间|None,模型:时间线模型,域起:object,域长:object,全长:object)->object:
        '轨道标上平移和焦点，并铺悬停线、选区、轮次界与记录条'
        显示更早=属性.get('hasEarlierRecords') and 域起==模型.起点
        轨属性={'class':'track','data-dsh-css':样式模块,'data-timeline-track':''}
        if 自身.平移中:
            轨属性['data-panning']='true'
        轨属性['aria-label']='时间线概览；水平拖动可聚焦事件'
        轨属性['tabIndex']=0
        最小选区=min(域长,全长/max(1,len(模型.跨度列)))
        域样式=时间线渲染.域样式(模型,域起,域长,全长)
        轨子=[]
        if 显示更早:
            轨子.append(自身.边界块(自身.加载更早中))
        if 自身.悬停 is not None and 自身.悬停.记录下标 is None and 自身.草稿 is None:
            轨子.append(div({
                'class':'hoverLine',
                'data-dsh-css':样式模块,
                'data-timeline-hover-line':'',
                'aria-hidden':'true',
            },样式={'--trajectory-hover-left':str(自身.悬停.比例*100)+'%'}))
        可见=None
        if 自身.草稿 is not None:
            可见=时间线区间工具.区间比例(自身.草稿,域起,域长,模型.起点,模型.终点)
        elif 选区 is not None:
            可见=时间线区间工具.区间比例(选区,域起,域长,模型.起点,模型.终点)
        if 可见 is not None:
            拖拽中=自身.草稿 is not None
            for 类名 in ('selection','selectionEdges'):
                轨子.append(时间线选区盒(类名,可见.起点,可见.终点,拖拽中))

        #视口里的轮次边界单独一层
        界子=[]
        for 界 in 模型.轮次界列:
            if 界.时刻<=模型.起点 or 界.时刻<域起 or 界.时刻>域起+域长:
                continue
            界子.append(时间线界标(界.回合,str((界.时刻-模型.起点)/全长*100)+'%'))
        轨子.append(时间线域层(
            {'class':'turnBoundaries','data-dsh-css':样式模块,'aria-hidden':'true'},
            界子,域样式,自身.动画视口))

        #视口里或当前选中的跨度画成记录条
        明细表=时间线渲染.明细表(轮次)
        活动=自身.草稿 if 自身.草稿 is not None else 选区
        选中=属性.get('selectedIndex')
        搜索=属性.get('searchMatchIndexes')
        条列=[]
        for 跨度 in 模型.跨度列:
            记下指针=自身.记指针(跨度.下标)
            结果=时间线渲染.条(
                跨度,域起,域长,全长,模型,选中,搜索,活动,明细表,记下指针,
            )
            if 结果 is None:
                continue
            条属性,条样式=结果
            if 模式=='time':
                条属性['data-equal-duration']='true'
            if 自身.悬停 is not None and 自身.悬停.记录下标==跨度.下标:
                条属性['data-hovered']='true'
            条列.append(span(条属性,样式=条样式))
        轨子.append(时间线域层(
            {'class':'lanes','data-dsh-css':样式模块,'data-timeline-domain':''},
            条列,域样式,自身.动画视口))

        #手势用这一轮的域，整页包成图盒
        自身.更新手势(轨属性,属性,模型,域起,域长,全长,模式,最小选区)
        轨=div(轨属性,*轨子)
        return section({
            'class':'root',
            'data-dsh-css':样式模块,
            'aria-label':'轨迹时间线',
            '滚轮滚动时':自身.滚轮,
        },div({'class':'plot','data-dsh-css':样式模块},车道标签(),轨))

    def 边界块(自身,加载中:object)->object:
        '加载更早历史的省略按钮'
        属性=自身.属性

        def 进入(事件:object):
            '悬停时清掉轨道上的十字线'
            事件.stopPropagation()
            自身.清悬停()

        def 挡住(事件:object):
            '不把指针交给轨道'
            事件.stopPropagation()

        def 点击_更早按钮(事件:object):
            '再加载一页更早历史'
            自身.加载更早()
        return 更早历史按钮(加载中,callable(属性.get('onLoadEarlier')),进入,挡住,点击_更早按钮)

    def 拆除(自身):
        '还在手势里就先摘下页面监听，再走基类'
        if callable(自身.拆手势):
            自身.拆手势()
            自身.拆手势=None
        super().拆除()
