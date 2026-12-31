'任务列表动作的渲染混入：触发器、菜单、逐行与实时输出面板'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,li,span,ul
lazy from pywebbridge.元素.SVG import svg
lazy from ..ui_基础界面组件 import ansi解析器#实时输出按行拆段
lazy from ..ui_基础界面组件 import 状态点标记#行首与触发器状态点
lazy from ..ui_基础界面组件 import path as 画稿#箭头与停止字形
lazy from .样式_任务列表动作 import 样式模块
lazy from .任务形状 import 作业,作业视图,停止阶段,作业视图,停止阶段
lazy from .任务形状 import 读任务列表规格,读任务快照
lazy from .任务形状 import 点状态,时长文,展示文

__all__=['任务列表渲染']

下箭头路径='M4 6L7.29289 9.29289C7.68342 9.68342 8.31658 9.68342 8.70711 9.29289L12 6'
停止路径='M12.5 2.5H3.5C2.94772 2.5 2.5 2.94772 2.5 3.5V12.5C2.5 13.0523 2.94772 13.5 3.5 13.5H12.5C13.0523 13.5 13.5 13.0523 13.5 12.5V3.5C13.5 2.94772 13.0523 2.5 12.5 2.5Z'


class 种类格(span):
    '一行作业的种类'
    def __init__(自身,种类:str):
        super().__init__({'class':'kind','data-dsh-css':样式模块},种类)


class 标签格(span):
    '一行作业的标签，悬停给全文'
    def __init__(自身,标签:str):
        super().__init__({'class':'label','data-dsh-css':样式模块,'title':标签},标签)


class 时长格(span):
    '一行作业的时长'
    def __init__(自身,文本:str):
        super().__init__({'class':'duration','data-dsh-css':样式模块},文本)


class 箭头盒(span):
    '展开箭头的座位'
    def __init__(自身,箭头:object):
        super().__init__({'class':'chevronBox','data-dsh-css':样式模块},箭头)


class 任务列表渲染:
    '任务列表动作的界面描述。只读这一轮的属性，不持有状态'
    def 计算描述(自身)->object:
        '读这一轮作业，画出触发器与菜单。没有可见作业时整颗收起'
        #读名册并排序，展开或停止已经不在的就清掉
        规格=读任务列表规格(自身.属性)
        快照=读任务快照(规格.作业.获取快照(),规格.会话标识)
        行表=list(快照.行表)
        行表.sort(key=作业.序)
        自身.本轮观测=快照.观测
        if 自身.展开键 is not None:
            还在=False
            for 作业项 in 行表:
                if 作业项.标识==自身.展开键:
                    还在=True
                    break
            if 还在 is not True:
                自身.展开键=None
        if 自身.停止阶段 is not None:
            还能停=False
            for 作业项 in 行表:
                if 作业项.标识==自身.停止阶段.作业标识:
                    if 作业项.状态=='running':
                        还能停=True
                    break
            if 还能停 is not True:
                自身.停止阶段=None

        #进行中和还没被清空的已结束才算可见
        进行行=[]
        已结束行=[]
        for 作业项 in 行表:
            if 作业项.进行中():
                进行行.append(作业项)
                continue
            if 作业项.标识 in 自身.已清空:
                continue
            已结束行.append(作业项)
        自身.本轮行表=行表
        可见数=len(进行行)+len(已结束行)
        if 可见数==0:
            自身.打开=False
            自身.展开键=None
            自身.停止阶段=None
            自身.已结束展开=None
            return span({'style':'display:contents'})

        #有进行中就报运行数，打开时再挂菜单
        有进行=len(进行行)>0
        if 有进行:
            计数=f'{len(进行行)} 个后台任务运行中'
        else:
            计数=f'{可见数} 个后台任务'
        子=[触发按钮(计数,有进行,自身.打开,自身.点击_触发按钮,自身.触发样式())]
        if 自身.打开:
            子.append(自身.计算菜单(进行行,已结束行,快照.观测))
        return span({
            'style':'display:contents',
            '键按下时':自身.按键,
        },*子)

    def 计算菜单(自身,进行行:list,已结束行:list,观测:dict)->object:
        '一列作业。进行中与已结束各一个分组头'
        #没有进行中时，已结束默认展开
        已结束展开=自身.已结束展开
        if 已结束展开 is None:
            已结束展开=len(进行行)==0

        #进行中一组，已结束带折叠和清空
        列表子=[]
        if len(进行行)>0:
            列表子.append(li({
                'class':'sectionHeader',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            },'进行中'))
            for 作业项 in 进行行:
                列表子.append(自身.计算行(作业项,观测,True))
        if len(已结束行)>0:
            if 已结束展开:
                箭头类='sectionChevronOpen'
            else:
                箭头类=None
            已结束钮=button({
                'type':'button',
                'class':'sectionToggle',
                'data-dsh-css':样式模块,
                'aria-expanded':'true' if 已结束展开 else 'false',
                '被点击时':自身.点击_已结束按钮,
            },箭头字形(箭头类,'sectionChevron'),span({},f'已结束 {len(已结束行)}'))
            列表子.append(li({
                'class':'sectionHeader',
                'data-dsh-css':样式模块,
            },已结束钮,button({
                'type':'button',
                'class':'sectionClear',
                'data-dsh-css':样式模块,
                '被点击时':自身.点击_清空按钮,
            },'清空')))
            if 已结束展开:
                for 作业项 in 已结束行:
                    列表子.append(自身.计算行(作业项,观测,False))
        return div({
            'data-menu-material':'translucent',
            'class':'menu',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },div({'aria-hidden':'true'}),
            ul({
                'class':'menuBody',
                'data-dsh-css':样式模块,
                'aria-label':'后台任务',
            },*列表子),样式=自身.菜单样式())

    def 计算行(自身,作业项:作业,观测:dict,进行:bool)->object:
        '一行作业。展开的那一条带实时输出面板'
        #进行中带状态和时长，已结束带展示文
        展开=自身.展开键==作业项.标识
        可观测=作业项.可观测()
        行子=[状态点标记(状态=点状态(作业项.状态),附加类='rowDot',
            额外属性={'data-dsh-css':样式模块})]
        if 进行:
            细节=''
            if 作业项.细节 is not None:
                细节=str(作业项.细节)
            状态属性={'class':'status','data-dsh-css':样式模块}
            if 细节=='':
                状态属性['hidden']=True
            行子.append(span({'class':'main','data-dsh-css':样式模块},
                span({'class':'primary','data-dsh-css':样式模块},
                    标签格(作业项.标签)),
                span({'class':'secondary','data-dsh-css':样式模块},
                    种类格(作业项.种类),
                    span(状态属性,细节),
                    时长格(时长文(作业项,自身.现在)),
                )))
            行子.append(箭头盒(箭头字形('chevronOpen' if 展开 else None)))
        else:
            行子.append(种类格(作业项.种类))
            行子.append(标签格(作业项.标签))
            行子.append(span({'class':'status','data-dsh-css':样式模块},
                展示文(作业项)))
            行子.append(时长格(时长文(作业项,自身.现在)))
            if 可观测:
                行子.append(箭头盒(箭头字形('chevronOpen' if 展开 else None)))

        #能观测的行才是按钮，运行中再加停止
        if 可观测:
            行=button({
                'type':'button',
                'class':'row' if 进行 else 'row rowSettled',
                'data-dsh-css':样式模块,
                'data-row':'',
                'aria-expanded':'true' if 展开 else 'false',
                'aria-label':自身.展开标签(作业项.标签,展开),
                '被点击时':自身.展开回调(作业项.标识),
            },*行子)
        else:
            行=span({
                'class':'row rowSettled rowStatic',
                'data-dsh-css':样式模块,
            },*行子)
        行线子=[行]
        if 作业项.状态=='running':
            行线子.append(停止按钮(作业项,自身.停止阶段,自身.停止回调(作业项.标识)))
        行线类='rowLine rowLineLive' if 进行 else 'rowLine'
        项子=[
            div({'class':行线类,'data-dsh-css':样式模块},*行线子),
        ]

        #展开且有观察时把面板挂在行下
        if 展开 and 作业项.标识 in 观测:
            项子.append(自身.画面板(作业项,观测[作业项.标识],进行))
        return li({'class':'item','data-dsh-css':样式模块},*项子)

    def 画面板(自身,作业项:作业,视图:作业视图,进行:bool)->object:
        '实时输出。行按段拼好，复制钮显示已复制或复制'
        #丢掉末尾全空的 ansi 行，并判断有没有正文
        文本=''
        if 视图.文本!='':
            文本=视图.文本
        行列表=ansi解析器.解析行(文本)
        if len(行列表)>1:
            末=行列表[-1]
            全空=True
            for 段 in 末:
                if 段['text']!='':
                    全空=False
                    break
            if 全空:
                行列表=行列表[:-1]
        空=True
        for 线 in 行列表:
            for 段 in 线:
                if 段['text'].strip()!='':
                    空=False
                    break
            if 空 is False:
                break
        有正文=(not 进行) or (not 空)

        #命令头和复制钮在上，正文或无输出在下
        终端属性={'data-terminal':''}
        if 进行:
            终端属性['data-running']=''
        if 有正文:
            终端属性['data-body']=''
        命令体=作业项.标签
        if 命令体.endswith('\n'):
            命令体=命令体[:-1]
        复制文='已复制' if 自身.复制中标识==作业项.标识 else '复制'
        头子=[]
        行号=1
        for 命令行 in 命令体.split('\n'):
            头子.append(div({'aria-label':'命令第 '+str(行号)+' 行'},命令行))
            行号=行号+1
        头子.append(button({
            'type':'button',
            'data-dsh-css':样式模块,
            '被点击时':自身.复制回调(作业项),
        },复制文))
        终端子=[div({},*头子)]
        if 有正文 and 空:
            终端子.append(div({},'（无输出）'))
        elif 有正文:
            for 线 in 行列表:
                终端子.append(div({},''.join(段['text'] for 段 in 线)))

        #缺口和断流单独提示
        面板子=[]
        if 视图.缺口:
            面板子.append(div({'class':'notice','data-dsh-css':样式模块},
                '……较早的输出已丢弃……'))
        if 视图.断流 is not None:
            面板子.append(div(
                {'class':'notice noticeError','data-dsh-css':样式模块},
                '实时输出流中断：'+str(视图.断流),
            ))
        面板子.append(div(终端属性,*终端子))
        return div({
            'class':'panel',
            'data-dsh-css':样式模块,
        },*面板子)

    def 展开标签(自身,标签:str,展开:bool)->str:
        '行按钮的可读名。点下去的动作与当前展开态相反'
        if 展开:
            return f'收起 {标签} 的实时输出'
        return f'展开 {标签} 的实时输出'


class 箭头字形(svg):
    '一像素下箭头。展开态只换类名'

    def __init__(自身,附加类:str|None=None,基础类:str='chevron'):
        类名=基础类
        if 附加类 is not None and 附加类!='':
            类名=类名+' '+附加类
        super().__init__({
            'width':'12',
            'height':'12',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'stroke-width':'1',
            'aria-hidden':'true',
            'class':类名,
            'data-dsh-css':样式模块,
        },画稿({'d':下箭头路径,'stroke':'currentColor'}))


class 触发按钮(button):
    '触发器。圆点、计数与箭头都在里面'

    def __init__(自身,计数:str,有进行:bool,打开:bool,点击:可调用,触发样式:dict):
        子=[]
        if 有进行:
            子.append(状态点标记(
                状态='ongoing',附加类='triggerDot',
                额外属性={'data-dsh-css':样式模块},
            ))
        子.append(span({'class':'count','data-dsh-css':样式模块},计数))
        子.append(箭头字形('triggerOpen' if 打开 else None))
        super().__init__({
            'type':'button',
            'class':'trigger',
            'data-dsh-css':样式模块,
            'aria-label':计数,
            'aria-expanded':'true' if 打开 else 'false',
            '被点击时':点击,
        },*子,样式=触发样式)


class 停止按钮(button):
    '两击停止。待确认态拉成胶囊，失败态留提示到计时结束'

    def __init__(自身,作业项:作业,停止阶段:停止阶段|None,点击:可调用):
        停止态='idle'
        if 停止阶段 is not None and 停止阶段.作业标识==作业项.标识:
            停止态=停止阶段.状态
        if 停止态=='armed':
            类名='stop stopArmed'
            标题='再次点击确认停止'
        elif 停止态=='failed':
            类名='stop stopFailed'
            标题='停止失败'
        else:
            标题=f'停止任务 {作业项.标签}'
            类名='stop'
        属性={
            'type':'button',
            'class':类名,
            'data-dsh-css':样式模块,
            'aria-label':标题,
            'title':标题,
            '被点击时':点击,
        }
        if 停止态=='pending':
            属性['disabled']=True
        停止文='确认停止' if 停止态=='armed' else ''
        super().__init__(属性,
            svg({
                'width':'10',
                'height':'10',
                'viewBox':'0 0 16 16',
                'fill':'none',
                'aria-hidden':'true',
            },画稿({'d':停止路径,'fill':'currentColor'})),
            span({'class':'stopLabel','data-dsh-css':样式模块},停止文),
        )
