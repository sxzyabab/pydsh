'设置根：侧栏底部的设置壳，含连接指示与引导'
from __future__ import annotations
lazy import time
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import 描边图标集,具名图标
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_槽位 import 登记表工具
lazy from ...工具.线程调度 import 线程调度器#最短可见与恢复确认定时走进程内定时堆
lazy from .桌面更新 import 桌面更新变了
lazy from .桌面更新指示器 import 桌面更新指示
lazy from .设置触发器与面板 import 设置触发器,壳变了
lazy from .样式_设置根 import 样式模块,所有样式

__all__=['设置根','所有样式']

#组件订阅的事实名。发布方分别是快捷键服务、槽位登记表与会话列表适配层
快捷键变了='shortcuts/changed'#快捷键服务广播
槽位变了='slots/changed'#槽位登记表广播
会话列表变了='session/list-changed'#会话列表适配层广播

恢复确认毫秒=2000
连接中最少可见毫秒=800


class 设置根工具:
    '设置根用到的时钟与规格读取'

    @staticmethod
    def 现在毫秒()->int:
        '页面时钟不可用，用本机毫秒'
        return int(time.time()*1000)

    @staticmethod
    def 读桌面阶段(状态:object)->object|None:
        '桌面更新快照里的阶段。没收到呈现或没有阶段时是 None'
        呈现=状态.呈现
        if type(呈现) is not dict:
            return None
        if 'phase' not in 呈现:
            return None
        return 呈现['phase']

    @staticmethod
    def 读设置根规格(属性:dict)->设置根规格:
        '''外部份额只在这里读一次。
        壳存储 的快照里 打开 只有 True 才算打开。
        快捷键 服务里找 settings.open；没有这条命令时快捷键为空。
        槽位 服务给出引导步骤。
        桌面更新 是服务对象，连接状态 是常量。
        会话面 的列表用来判引导是否活跃。
        wide 只有 True 才算宽栏。
        '''
        壳状态=属性['壳存储'].读快照()
        打开=壳状态.打开 is True
        快捷=None
        for 行 in 属性['快捷键'].读目录():
            if 行['id']=='settings.open':
                快捷=行
                break
        if 快捷 is None:
            快捷键,快捷读法=(),None
        else:
            原始键=快捷.get('keys')
            快捷键=() if type(原始键) not in (list,tuple) else tuple(原始键)
            快捷读法=快捷.get('aria')
        状态=属性['会话面'].list.取快照()
        主=None
        for 会话 in 状态['byId'].values():
            保留=会话['retainedBy']
            次数=保留.get('mainView')
            if 次数 is not None and 次数>0:
                主=会话
                break
        空白=主 is None or 主.get('blank') is True
        引导活跃=状态['phase']=='ready' and 空白
        步表=[]
        for 条目 in 属性['槽位'].读条目('settings.onboarding'):
            选项=条目['options']
            标识=选项.get('id')
            if 标识 is None:
                标识=''
            序=选项.get('order')
            if 序 is None:
                序=0
            步表.append(引导序项(标识=标识,顺序=序))
        def 按序(行:引导序项)->object:
            '引导步骤按登记顺序升序'
            return 行.顺序
        步表.sort(key=按序)
        引导步骤列=tuple(引导步骤(标识=步.标识) for 步 in 步表)
        return 设置根规格(
            是否宽栏=属性['wide'] is True,
            打开=打开,
            存储=属性['壳存储'],
            快捷键=快捷键,
            快捷读法=快捷读法,
            桌面视图=属性['桌面更新'].读快照(),
            连接=属性['连接状态'],
            引导活跃=引导活跃 is True,
            引导步骤=引导步骤列,
        )


@数据类(frozen=True)
class 引导序项:
    '排序用的步骤标识和登记顺序'
    标识:object
    顺序:object


################################ 规格 ################################

@数据类(frozen=True)
class 引导步骤:
    '设置引导的一步'
    标识:object


@数据类(frozen=True)
class 设置根规格:
    '设置根这一轮要显示的所有东西'
    是否宽栏:bool
    打开:bool
    存储:object
    快捷键:tuple
    快捷读法:object
    桌面视图:dict
    连接:object
    引导活跃:bool
    引导步骤:tuple


################################ 设置根 ################################

class 设置根(组件):
    '侧栏底部的设置触发器与连接指示。设置对话框在 shell.overlay 上'
    __样式表__=所有样式
    必需份额=(
        'wide','renderSlot','壳存储','快捷键','槽位','桌面更新','连接状态',
        '会话面','reconnect',
    )
    __监听事件__=(壳变了,快捷键变了,槽位变了,桌面更新变了,会话列表变了)

    def __init__(自身,属性:dict):
        '记下引导进度与连接指示的定时器'
        super().__init__(属性)
        自身.指示状态=None
        自身.请求引导=None
        自身.已完成引导=set()
        自身.显示恢复=False
        自身.保持连接中=False
        自身.连接中显示于=None
        自身.上次连接=None
        自身.连接已记=False
        自身.恢复定时=None
        自身.保持定时=None
        自身.已拆=False
        自身.启动槽=None
        自身.引导槽=()
        自身.规格=None

    def 子组件(自身)->tuple:
        '桌面更新指示随行显示；启动器槽没人接时用设置触发器顶上'
        规格=设置根工具.读设置根规格(自身.属性)
        自身.规格=规格
        自身.同步连接(规格)
        自身.指示状态=自身.算指示状态(规格)
        步骤,_待关闭=自身.定引导(规格)
        阶段=设置根工具.读桌面阶段(规格.桌面视图)
        #安装阶段不因连接指示把更新角标藏起来
        隐藏=自身.指示状态 is not None and 阶段!='installing'
        声明=[('指示'+str((规格.是否宽栏,隐藏)),桌面更新指示,{
            'wide':规格.是否宽栏,
            'hidden':隐藏,
            'view':规格.桌面视图,
            'onOpen':自身.属性['桌面更新'].打开,
        })]
        拥有={
            'wide':规格.是否宽栏,
            'settingsOpen':规格.打开,
            'openSettings':规格.存储.打开,
            'openOnboarding':自身.打开引导,
        }
        if len(规格.快捷键)>0:
            拥有['settingsShortcut']={
                'keys':list(规格.快捷键),
                'aria':规格.快捷读法,
            }
        槽=自身.属性['renderSlot']('settings.launcher',拥有)
        if 槽 is None:
            声明.append(('触发器'+str(规格.是否宽栏),设置触发器,{
                'wide':规格.是否宽栏,
                '打开':规格.打开,
                '快捷键':规格.快捷键,
                '快捷读法':规格.快捷读法,
                'openSettings':规格.存储.打开,
                'renderSlot':自身.属性['renderSlot'],
            }))
        自身.启动槽=槽
        自身.引导槽=自身.读引导槽(规格,步骤)
        return tuple(声明)

    def 读引导槽(自身,规格:设置根规格,步骤:引导步骤|None)->tuple:
        '引导槽按当前步骤取节点；没有步骤就不取'
        if 步骤 is None:
            return ()

        def 完成这一步(步骤标识:object=步骤.标识):
            '这一步结束时带上它的标识'
            自身.完成引导(步骤标识)

        槽=自身.属性['renderSlot']('settings.onboarding',{
            'stepId':步骤.标识,
            'explicit':自身.请求引导 is not None,
            'complete':完成这一步,
            'openSection':规格.存储.打开分区,
        },{'only':步骤.标识})
        if 槽 is None:
            return ()
        if type(槽) in (list,tuple):
            return tuple(槽)
        return (槽,)

    def 读本轮标识(自身,规格:设置根规格)->tuple:
        '这一轮两个子坑的标识。设置根不参与子组件的监听，标识按宽窄与开合取'
        阶段=设置根工具.读桌面阶段(规格.桌面视图)
        隐藏=自身.指示状态 is not None and 阶段!='installing'
        return '指示'+str((规格.是否宽栏,隐藏)),'触发器'+str(规格.是否宽栏)

    def 渲染(自身)->object:
        '一行触发器与连接指示，后面接引导。桌面更新指示自己按显示态藏'
        规格=自身.规格
        if 规格 is None:
            规格=设置根工具.读设置根规格(自身.属性)
        指示标识,触发器标识=自身.读本轮标识(规格)
        行子=[]
        if 自身.启动槽 is not None:
            行子.append(自身.启动槽)
        else:
            触发器坑=自身.取坑(触发器标识)
            if 触发器坑 is not None:
                行子.append(触发器坑)
        连接描述=自身.计算连接指示(自身.指示状态)
        if 连接描述 is not None:
            行子.append(连接描述)
        指示坑=自身.取坑(指示标识)
        if 指示坑 is not None:
            行子.append(指示坑)
        行类='triggerRow'
        if 规格.是否宽栏 is False:
            行类='triggerRow railRow'
        return div({'style':'display:contents'},
            div({'class':行类,'data-dsh-css':样式模块},*行子),
            *自身.引导槽)

    def 定引导(自身,规格:设置根规格)->tuple:
        '显式请求优先，其次第一条未完成'
        if 规格.引导活跃 is False and len(自身.已完成引导)>0:
            自身.已完成引导=set()
        步骤=None
        if 自身.请求引导 is not None:
            for 步 in 规格.引导步骤:
                if 步.标识==自身.请求引导:
                    步骤=步
                    break
        elif 规格.引导活跃:
            for 步 in 规格.引导步骤:
                if 步.标识 not in 自身.已完成引导:
                    步骤=步
                    break
        return 步骤,False

    def 同步连接(自身,规格:设置根规格):
        '连接变了就记下，并按最短可见与恢复确认排两个定时'
        连接=规格.连接
        if 自身.连接已记 is True and 连接==自身.上次连接:
            return
        先前=连接 if 自身.连接已记 is False else 自身.上次连接
        自身.上次连接=连接
        自身.连接已记=True
        #从断开或连接中回到已连接时，先亮一下已恢复
        if 连接!='connected':
            自身.显示恢复=False
        elif 先前=='disconnected' or 先前=='connecting':
            自身.显示恢复=True
        自身.停保持()
        if 连接=='connecting':
            自身.保持连接中=False
            自身.连接中显示于=设置根工具.现在毫秒()
        else:
            显示于=自身.连接中显示于
            自身.连接中显示于=None
            if 显示于 is None:
                自身.保持连接中=False
            else:
                剩余=连接中最少可见毫秒-(设置根工具.现在毫秒()-显示于)
                if 剩余>0:
                    自身.保持连接中=True
                    自身.保持定时=线程调度器.排期(剩余,自身.放开保持)
                else:
                    自身.保持连接中=False
        if 自身.显示恢复 and 自身.保持连接中 is False:
            if 自身.恢复定时 is None:
                自身.恢复定时=线程调度器.排期(恢复确认毫秒,自身.收起恢复)
        else:
            自身.停恢复()

    def 算指示状态(自身,规格:设置根规格)->str|None:
        '连接中与保持中的最短显示优先，其次是断开与刚恢复'
        if 规格.连接=='connecting' or 自身.保持连接中:
            return 'connecting'
        if 规格.连接=='disconnected':
            return 'disconnected'
        if 自身.显示恢复:
            return 'recovered'
        return None

    def 计算连接指示(自身,状态:str|None)->object:
        '断开与连接中是一颗重连按钮，已恢复是一行状态。没有状态就不占位'
        if 状态 is None:
            return None
        if 状态=='recovered':
            return 已恢复状态行()
        return 重连按钮(状态,自身.重连)

    def 重连(自身,_事件:object=None):
        '请求立刻重连'
        自身.属性['reconnect']()

    def 打开引导(自身,标识:object):
        '先点名这一步引导，再关掉设置'
        自身.请求引导=标识
        自身.属性['壳存储'].关闭()
        自身.刷新()

    def 完成引导(自身,标识:object):
        '这一步结束。显式请求清掉，已完成的不重复记'
        自身.请求引导=None
        if 标识 not in 自身.已完成引导:
            下一=set(自身.已完成引导)
            下一.add(标识)
            自身.已完成引导=下一
        自身.刷新()

    def 放开保持(自身):
        '连接中最短显示结束'
        自身.保持定时=None
        if 自身.已拆:
            return
        自身.保持连接中=False
        自身.刷新()

    def 收起恢复(自身):
        '两秒后收起已连接'
        自身.恢复定时=None
        if 自身.已拆:
            return
        自身.显示恢复=False
        自身.刷新()

    def 停保持(自身):
        '停掉连接中最短显示'
        if 自身.保持定时 is None:
            return
        自身.保持定时()
        自身.保持定时=None

    def 停恢复(自身):
        '停掉恢复确认'
        if 自身.恢复定时 is None:
            return
        自身.恢复定时()
        自身.恢复定时=None

    def 拆除(自身):
        '停定时，再走外壳。子组件由渲染器拆'
        if 自身.已拆:
            return
        自身.已拆=True
        自身.停保持()
        自身.停恢复()
        自身.启动槽=None
        自身.引导槽=()
        super().拆除()


class 已恢复状态行(div):
    '连接刚恢复的一行状态'

    def __init__(自身):
        标签='连接成功'
        super().__init__({'role':'status','aria-label':标签},
            span({'aria-hidden':'true'},描边图标集.勾描边({'size':14})),
            span({},标签))


class 重连按钮(button):
    '连接异常时点击立即重连；连接中换成进行中的字'

    def __init__(自身,状态:str,重连:可调用):
        if 状态=='connecting':
            图标子=状态点标记(状态='ongoing',边长=14)
            字='重新连接中...'
            标签='连接中断，正在重试，点击立即重连'
        else:
            图标子=具名图标.刷新14({'size':14})
            字='连接异常，刷新重试'
            标签='连接异常，点击立即重连'
        super().__init__({
            'type':'button',
            'data-phase':状态,
            'aria-label':标签,
            '被点击时':重连,
        },
            span({'aria-hidden':'true'},图标子),
            span({},字),
        )
