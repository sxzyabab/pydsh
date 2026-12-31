'侧栏底部的 Cordis 面板：徽章、插件行、审批与运行控制'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from collections import namedtuple as 具名元组
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import (
    button,
    div,
    h3,
    header,
    label,
    li,
    option,
    p,
    section,
    select,
    span,
    ul,
)
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import (
    描边图标工具,
    常规描边,
    描边图标集,
    svg,
    path,
    circle,
)
lazy from ...客户端.ui_基础界面组件 import 状态点标记,状态点所有样式
lazy from ...客户端.ui_基础界面组件 import 摆位规格,锚名工具
lazy from .状态 import 状态工具,清单变了,主视图变了
lazy from .样式_面板 import 样式模块,所有样式

__all__=['面板','面板工具']

状态文案={#面板状态的中文
    'idle':'待激活',
    'awaiting-approval':'待审批',
    'client-pending':'Client 待激活',
    'running':'运行中',
    'failed':'运行失败',
}
播放路径=[#IconPlayOutlineRegular
    'M8 14.5C11.5899 14.5 14.5 11.5899 14.5 8C14.5 4.41015 11.5899 1.5 8 1.5C4.41015 1.5 1.5 4.41015 1.5 8C1.5 11.5899 4.41015 14.5 8 14.5Z',
    'M10.3329 7.91346C10.3996 7.95195 10.3996 8.04818 10.3329 8.08667L6.78304 10.1362C6.71638 10.1747 6.63304 10.1266 6.63304 10.0496L6.63304 5.95055C6.63304 5.87357 6.71638 5.82546 6.78304 5.86395L10.3329 7.91346Z',
]
垃圾桶路径=[#IconTrashOutlineRegular
    'M1.28149 3.88831H14.7187',
    'M5.41602 3.88833V2.47962C5.41602 2.29282 5.52492 2.11366 5.71876 1.98157C5.9126 1.84948 6.17551 1.77527 6.44964 1.77527H9.55053C9.82466 1.77527 10.0876 1.84948 10.2814 1.98157C10.4753 2.11366 10.5842 2.29282 10.5842 2.47962V3.88833',
    'M2.57349 3.88831L3.19366 13.2943C3.21937 13.5502 3.33952 13.7872 3.53065 13.9593C3.72178 14.1313 3.97016 14.2259 4.22729 14.2246H11.7728C12.0299 14.2259 12.2783 14.1313 12.4694 13.9593C12.6605 13.7872 12.7807 13.5502 12.8064 13.2943L13.4266 3.88831',
    'M6.44946 6.98926V11.1238',
    'M9.55054 6.98926V11.1238',
]
插件路径='M3.16143 6.59068L1.75205 8.00006L3.10619 9.35419L2.39908 10.0613L0.832948 8.49517C0.559581 8.2218 0.559582 7.77831 0.832948 7.50494L2.45432 5.88357L3.16143 6.59068ZM8.49511 15.1671C8.22176 15.4405 7.77826 15.4404 7.50489 15.1671L5.93461 13.5968L6.64172 12.8897L8 14.248L9.40938 12.8386L10.1165 13.5457L8.49511 15.1671ZM15.1671 7.50494C15.4403 7.7782 15.4401 8.22179 15.1671 8.49517L13.652 10.0102L12.9449 9.30309L14.248 8.00006L12.8897 6.64178L13.5968 5.93467L15.1671 7.50494ZM9.35414 3.10624L8 1.7521L6.69696 3.05514L5.98986 2.34803L7.50489 0.833003C7.77828 0.559981 8.22186 0.559752 8.49511 0.833003L10.0612 2.39913L9.35414 3.10624Z'#IconCordisPluginOutlineRegular

@数据类(frozen=True)
class 面板视图:
    '面板分组用的一行：清单行加上可选活动'
    插件标识:object
    会话标识:object
    列出:object
    活动:object


class 面板工具:
    '面板选包、可见状态与阻塞行排序'

    @staticmethod
    def 选定包标识(视图:面板视图,已选:dict)->object:
        '已选的包还在列表里就用它，否则用待切换、当前、最后一份或活动包'
        插件=视图.插件标识
        列出=视图.列出
        活动=视图.活动
        选中=已选[插件] if 插件 in 已选 else None
        if 选中 is not None and 列出 is not None:
            for 包 in 列出.包列表:
                if 包.包标识==选中:
                    return 选中
        if 列出 is not None and 列出.下一包标识 is not None:
            return 列出.下一包标识
        if 列出 is not None and 列出.当前包标识 is not None:
            return 列出.当前包标识
        if 列出 is not None and len(列出.包列表)>0:
            return 列出.包列表[-1].包标识
        if 活动 is not None:
            return 活动.包标识
        return None

    @staticmethod
    def 面板可见状态(视图:面板视图,选中包:object,已加载:object)->str:
        '待审批和失败优先，其余跟可见状态走'
        列出=视图.列出
        活动=视图.活动
        最近=None if 列出 is None else 列出.最近运行
        活动阶段=None if 活动 is None else 活动.阶段
        if 活动阶段=='awaiting-approval' or (最近 is not None and 最近.状态=='awaiting-approval'):
            return 'awaiting-approval'
        if 最近 is not None and 最近.状态=='failed' and 最近.包标识==选中包:
            return 'failed'
        if 列出 is None or 列出.活动运行 is None:
            return 'idle'
        return 状态工具.可见状态(列出,列出.活动运行.包标识,已加载)

    @staticmethod
    def 阻塞优先(行列表:list)->list:
        '等审批的行放在前面'
        前面=[]
        后面=[]
        for 运行行 in 行列表:
            活动=运行行.活动
            阶段=None if 活动 is None else 活动.阶段
            if 阶段=='awaiting-approval':
                前面.append(运行行)
            else:
                后面.append(运行行)
        return 前面+后面

行事实=具名元组('行事实',[
    '插件','列出','活动','选中包','选中元','活动运行','活动元','会话',
    '名称','用途','状态','点态','等待','忙','运行模式','当前包','下一包',
    '包项','活动版本','失败句','宿主句','动作错','渲染句','渲染槽','渲染已恢复',
    '可以启动','可以换包','可以再接','可以停','可以移','可过渡',
])
行事实.__doc__='一行插件在这一轮要显示与执行的全部东西'

class 徽章(button):
    '侧栏底部的 Cordis 触发器。宽轨带文案与运行数'
    def __init__(自身,宽:bool,行数:int,审批数:int,打开:bool,在跑:int,锚名:str,点击回调:可调用):
        '图标、文案与计数都按宽轨与否一次造好'
        尺寸=16 if 宽 else 18
        子=[
            svg({'width':str(尺寸),'height':str(尺寸),'viewBox':'0 0 16 16',
                'fill':'none','xmlns':'http://www.w3.org/2000/svg',
                'aria-hidden':'true','stroke-width':str(常规描边)},
                path({'d':插件路径,'fill':'currentColor'}),
                circle({'cx':'8','cy':'8','r':'1.76221','stroke':'currentColor'}))]
        if 宽:
            子.append(span({'class':'badgeLabel','data-dsh-css':样式模块},'Cordis Plugin'))
            子.append(span({'class':'badgeCount','data-dsh-css':样式模块},str(在跑)+' running'))
        属性={'data-dsh-css':样式模块,'class':'badge','type':'button',
            'data-cordis-badge':str(行数),'data-cordis-approval-badge':str(审批数),
            'aria-label':'Cordis 插件','aria-expanded':'true' if 打开 else 'false',
            '被点击时':点击回调}
        if 审批数>0:
            属性['data-active']=''
        super().__init__(属性,*子,样式={'锚点名称':锚名})#面板按这个名字贴到徽章上沿

class 面板头(header):
    '面板的固定标题'
    def __init__(自身):
        '一行标题'
        super().__init__({'class':'header','data-dsh-css':样式模块},
            span({'class':'title','data-dsh-css':样式模块},'Cordis 插件'))

class 会话组(section):
    '一组会话标题与插件行'
    def __init__(自身,标题:str,行们:list):
        '组名与行列表'
        super().__init__({'data-dsh-css':样式模块},
            h3({'class':'group','data-dsh-css':样式模块},标题),
            ul({'class':'rows','data-dsh-css':样式模块},*行们))

class 行内状态(span):
    '状态点与状态字'
    def __init__(自身,点态:str,文字:str):
        '点跟着一句状态字'
        super().__init__({'class':'rowStatus','data-dsh-css':样式模块},
            状态点标记(状态=点态),
            span({'data-dsh-css':样式模块},文字))

class 版本下拉(label):
    '多版本时的包选择'
    def __init__(自身,包项:tuple,选中包:object,忙:bool,变更:可调用):
        '选项按包号与名字造，选中项写 selected'
        选项=[]
        for 包号,名字 in 包项:
            项属性={'value':str(包号)} if 包号!=选中包 else {'value':str(包号),'selected':True}
            选项.append(option(项属性,str(名字)+' · '+str(包号)))
        选属性={'已变更时':变更}
        if 忙:
            选属性['disabled']=True
        super().__init__({'class':'versionPicker','data-dsh-css':样式模块},
            span({'data-dsh-css':样式模块},'版本'),
            select(选属性,*选项))

class 过渡条(div):
    '待切换版本与重试、回退'
    def __init__(自身,当前包:object,下一包:object,忙:bool,重试:可调用,回退:可调用):
        '两侧版本文字与两个动作'
        钮列=[button({'type':'button','disabled':True if 忙 else None,'被点击时':重试},'重试')]
        if 当前包 is not None:
            钮列.append(button({'type':'button','被点击时':回退},'回退'))
        现文='' if 当前包 is None else '当前：'+str(当前包)
        下文='待切换：'+str(下一包)
        super().__init__({'class':'transition','data-dsh-css':样式模块},
            span({'data-dsh-css':样式模块},现文),
            span({'data-dsh-css':样式模块},下文),
            div({'class':'transitionActions','data-dsh-css':样式模块},*钮列))

class 插件行(li):
    '一个插件这一轮的整行'
    def __init__(自身,事实:object,动作钮:list,改版本:可调用,重试:可调用,回退:可调用):
        '按这一行的事实铺出全部段落'
        属性={'data-dsh-css':样式模块,'class':'row',
            'data-cordis-row':str(事实.插件),'data-cordis-status':事实.状态}
        if 事实.等待 is not None:
            属性['data-cordis-awaiting']=''
        子=[
            div({'class':'rowHead','data-dsh-css':样式模块},
                span({'class':'rowId','data-dsh-css':样式模块},str(事实.插件)),
                span({'class':'rowName','data-dsh-css':样式模块},事实.名称),
                行内状态(事实.点态,状态文案[事实.状态]))]
        if 事实.包项 is not None:
            子.append(版本下拉(事实.包项,事实.选中包,事实.忙,改版本))
        子.append(div({'class':'rowDetail','data-dsh-css':样式模块},
            span({'class':'rowPurpose','data-dsh-css':样式模块},事实.用途),
            div({'class':'rowActions','data-dsh-css':样式模块},*动作钮)))
        if 事实.可过渡 is True:
            子.append(过渡条(事实.当前包,事实.下一包,事实.忙,重试,回退))
        for 句 in (事实.失败句,事实.宿主句,事实.动作错):
            if 句 is not None:
                子.append(div({'class':'rowError','data-dsh-css':样式模块,'role':'alert'},句))
        if 事实.渲染句 is not None:
            错属性={'class':'rowError','data-dsh-css':样式模块,'role':'alert',
                'data-cordis-render-failure':事实.渲染槽}
            if 事实.渲染已恢复 is True:
                错属性['data-cordis-render-abdicated']=''
            子.append(div(错属性,事实.渲染句))
        if 事实.活动版本 is not None:
            子.append(span({'class':'activeVersion','data-dsh-css':样式模块},
                '运行中: '+str(事实.活动版本[0])+' · '+str(事实.活动版本[1])))
        super().__init__(属性,*子)

class 面板(组件):
    '侧栏底部的插件清单、审批和运行控制'
    __样式表__=(*所有样式,*状态点所有样式)
    必需份额=(
        '清单','活动运行','运行错误','已加载','渲染失败','uiSession',
        'onRun','onStop','onRemove','onRefresh',
    )
    __监听事件__=(清单变了,主视图变了)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只建跨轮状态，画面每轮从份额重算'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False
        自身.已选={}
        自身.待定=set()
        自身.动作错误={}
        自身.已见审批=set()
        自身.锚名=锚名工具.新锚名('Cordis面板')#徽章与面板写同一个字符串，位置由 CSS 锚点算
        自身.重读()#首轮读一次清单。此刻还没登记事件，清单发布回来不会重入本实例

    def 渲染(自身)->object:
        '先读五份快照算出计数与行，再交面板与徽章的一整棵描述'
        属性=自身.属性
        自身.清单=属性['清单'].读快照()
        活动表=属性['活动运行'].读快照()
        失败表=属性['运行错误'].读快照()
        已加载=属性['已加载'].读快照()
        渲染失败表=属性['渲染失败'].读快照()
        当前=属性['uiSession'].读主视图标识()
        自身.自动打开(活动表)
        全部,我的,别人的=自身.分组(活动表,当前)
        我的行=tuple(自身.算行(视,已加载,失败表,渲染失败表) for 视 in 我的)
        别人行=tuple(自身.算行(视,已加载,失败表,渲染失败表) for 视 in 别人的)
        宽=属性.get('wide') is True
        子=[]
        if 自身.打开 is True:
            子.append(自身.造面板(我的行,别人行))
        行数=len(全部)
        审批数=自身.数审批(活动表)
        在跑=自身.数在跑(全部,已加载)
        子.append(div({'class':'footerButtons','data-dsh-css':样式模块},
            徽章(宽,行数,审批数,自身.打开,在跑,自身.锚名,自身.点击_徽章按钮)))
        return div({'class':'layer' if 宽 else 'layer rail','data-dsh-css':样式模块},*子)

    def 造面板(自身,我的行:tuple,别人行:tuple)->object:
        '固定面板：头、读取失败句、说明句与两组会话'
        正文=[]
        错误=自身.清单.错误
        if 错误 is not None:
            正文.append(p({'class':'readError','role':'alert','data-dsh-css':样式模块},'读取插件清单失败：'+str(错误)))
        说明=自身.说明文(我的行,别人行)
        if 说明 is not None:
            正文.append(p({'class':'note','data-dsh-css':样式模块},说明))
        if len(我的行)>0:
            正文.append(会话组('当前会话',自身.造行们(我的行)))
        if len(别人行)>0:
            正文.append(会话组('其他会话',自身.造行们(别人行)))
        摆位=摆位规格(锚点侧='top',对齐='start',间隙=8,边距=12).定位样式(自身.锚名)
        return section({'data-dsh-css':样式模块,'class':'panel',
            'data-cordis-panel':'','aria-label':'Cordis 插件'},
            面板头(),
            div({'class':'body','data-dsh-css':样式模块},*正文),
            样式=摆位)#位置归 CSS 锚点，面板跟着徽章自己走

    def 说明文(自身,我的行:tuple,别人行:tuple)->str|None:
        '读取中或读完了还是空，两种情况同一句'
        if 自身.清单.已读 is not True and 自身.清单.错误 is None:
            return '读取中…'
        if 自身.清单.已读 is True and len(我的行)==0 and len(别人行)==0:
            return '还没有定义任何插件'

    def 造行们(自身,行们:tuple)->list:
        '逐行造出这一组的插件行与它们的回调'
        行列=[]
        for 事实 in 行们:
            行列.append(插件行(
                事实,自身.造动作钮(事实),自身.改版本(事实.插件),
                自身.点击_过渡按钮(事实,'重试'),自身.点击_过渡按钮(事实,'回退')))
        return 行列

    def 改版本(自身,插件:object)->可调用:
        '记住这一插件选中的包'
        def 变更(事件:object):
            自身.已选[插件]=事件.target.value
            自身.刷新()
        return 变更

    def 造动作钮(自身,事实:object)->list:
        '按这一行能做的动作造图标按钮'
        钮列=[]
        if 事实.等待 is not None:
            钮列.append(自身.动作钮('仅允许此版本',描边图标集.勾描边({'size':14}),{'data-cordis-approve':事实.等待},自身.点击_审批按钮(事实,'一次'),事实.忙))
            双=span({'class':'doubleCheck','data-dsh-css':样式模块,'aria-hidden':'true'},描边图标集.勾描边({'size':12}),描边图标集.勾描边({'size':12}))
            钮列.append(自身.动作钮('允许此插件的后续版本',双,{'data-cordis-approve-plugin':事实.等待},自身.点击_审批按钮(事实,'后续'),事实.忙))
            钮列.append(自身.动作钮('拒绝',描边图标集.关闭描边({'size':14}),{'data-cordis-decline':事实.等待},自身.点击_审批按钮(事实,'拒绝'),事实.忙))
        if 事实.可以启动 is True or 事实.可以换包 is True:
            半=事实.选中元 is not None and 事实.选中元.有客户端半 is True
            钮列.append(自身.动作钮('运行',自身.播放图标(),{'data-cordis-switch':'run'},自身.点击_运行按钮(事实,事实.选中包,事实.运行模式,半),事实.忙))
        if 事实.可以再接 is True:
            钮列.append(自身.动作钮('运行',自身.播放图标(),{'data-cordis-switch':'run'},自身.点击_运行按钮(事实,事实.活动运行.包标识,'run',True),事实.忙))
        if 事实.可以停 is True:
            钮列.append(自身.动作钮('停止',描边图标集.停止填充({'size':14}),{'data-cordis-switch':'stop'},自身.点击_宿主按钮(事实,'停止'),事实.忙))
        if 事实.可以移 is True:
            钮列.append(自身.动作钮('移除',描边图标工具.描边图标({'size':14},'0 0 16 16',垃圾桶路径,14,常规描边),{'data-cordis-remove':事实.插件},自身.点击_宿主按钮(事实,'移除'),事实.忙))
        return 钮列

    def 播放图标(自身)->object:
        '播放描边图标。图标库只提供描边图标这一条路'
        return 描边图标工具.描边图标({'size':14},'0 0 16 16',播放路径,14,常规描边)

    def 动作钮(自身,标签:str,图标:object,数据:dict,点击回调:可调用,禁用:bool)->object:
        '一颗动作按钮。提示文案并入 title 与 aria-label'
        属性={'data-dsh-css':样式模块,'class':'actionButton','type':'button',
            'aria-label':标签,'title':标签}
        for 名,值 in 数据.items():
            属性[名]=str(值)
        if 禁用 is True:
            属性['disabled']=True
        属性['被点击时']=点击回调
        return button(属性,图标)

    def 点击_审批按钮(自身,事实:object,方式:str)->可调用:
        '批一次、批这个插件的后续版本，或拒绝'
        def 点击_审批按钮(事件:object=None):
            if 方式=='拒绝':
                自身.属性['onDecline'](事实.等待)
            else:
                自身.属性['onApprove'](事实.等待,方式=='后续')
            自身.打开=False
            自身.刷新()#开合是本地状态，渲染器不会替它醒一次
        return 点击_审批按钮

    def 点击_运行按钮(自身,事实:object,包:object,模式:str,半:bool)->可调用:
        '把一次运行请求交给宿主'
        def 点击_运行按钮(事件:object=None):
            自身.属性['onRun']({'agentId':事实.会话,'pluginId':事实.插件,
                'packageId':包,'mode':模式,'hasClientHalf':半})
        return 点击_运行按钮

    def 点击_宿主按钮(自身,事实:object,种类:str)->可调用:
        '停止或移除这个插件，结果留在这一行'
        def 动作():
            if 种类=='停止':
                return 自身.属性['onStop'](事实.会话,事实.插件)
            return 自身.属性['onRemove'](事实.会话,事实.插件)
        def 点击_宿主按钮(事件:object=None):
            自身.跑动作(事实.插件,动作)
        return 点击_宿主按钮

    def 点击_过渡按钮(自身,事实:object,种类:str)->可调用:
        '重试待切换的那一份，或回退到当前这份'
        def 动作():
            if 种类=='重试':
                包=事实.下一包
                模式='run' if 事实.当前包 is None else 'update'
            else:
                包=事实.当前包
                模式='run'
            元=状态工具.查找包元(事实.列出,包)
            自身.属性['onRun']({'agentId':事实.会话,'pluginId':事实.插件,
                'packageId':包,'mode':模式,
                'hasClientHalf':元 is not None and 元.有客户端半 is True})
        def 点击_过渡按钮(事件:object=None):
            自身.跑动作(事实.插件,动作)
        return 点击_过渡按钮

    def 跑动作(自身,插件:object,动作:可调用):
        '同一插件同时只做一件。失败留在这一行'
        if 插件 in 自身.待定:
            return
        自身.待定.add(插件)
        自身.动作错误.pop(插件,None)
        try:
            结果=动作()
            if 结果 is not None and 结果.get('ok') is not True:
                消息=结果.get('message')
                自身.动作错误[插件]='operation failed' if 消息 is None else 消息
        except Exception as 错误:
            自身.动作错误[插件]=str(错误)
        finally:
            自身.待定.discard(插件)
            自身.重读()
        自身.刷新()

    def 点击_徽章按钮(自身,事件:object=None):
        '打开或收起面板。打开时重读清单'
        自身.打开=not 自身.打开
        if 自身.打开:
            自身.重读()
        自身.刷新()

    def 重读(自身):
        '重读清单。回调不在就不读'
        刷新=自身.属性.get('onRefresh')
        if callable(刷新):
            刷新()

    def 自动打开(自身,活动表:object):
        '新出现的审批号会把面板撑开'
        现在=set()
        for 活动 in 活动表:
            if 活动.阶段=='awaiting-approval' and 活动.请求标识 is not None:
                现在.add(活动.请求标识)
        发现=False
        for 请求号 in 现在:
            if 请求号 not in 自身.已见审批:
                发现=True
                break
        自身.已见审批=现在
        if 发现:
            自身.打开=True

    def 分组(自身,活动表:object,当前:object)->tuple:
        '清单行和只有活动的行合起来，按会话分成我的和别人的'
        按插件={}
        for 列出 in 自身.清单.行列表:
            活动=自身.找活动(活动表,列出.插件标识)
            会话=列出.会话标识
            if 活动 is not None and 活动.会话标识 is not None:
                会话=活动.会话标识
            按插件[列出.插件标识]=面板视图(列出.插件标识,会话,列出,活动)
        for 活动 in 活动表:
            if 活动.插件标识 in 按插件:
                continue
            按插件[活动.插件标识]=面板视图(活动.插件标识,活动.会话标识,None,活动)
        全部=list(按插件.values())
        我的=[]
        别人的=[]
        for 视 in 全部:
            if 当前 is not None and 视.会话标识==当前:
                我的.append(视)
            else:
                别人的.append(视)
        return 全部,面板工具.阻塞优先(我的),面板工具.阻塞优先(别人的)

    def 数审批(自身,活动表:object)->int:
        '等审批的个数'
        计数=0
        for 活动 in 活动表:
            if 活动.阶段=='awaiting-approval':
                计数=计数+1
        return 计数

    def 数在跑(自身,全部:list,已加载:object)->int:
        '正在跑的个数'
        return sum(1 for 视 in 全部
            if 面板工具.面板可见状态(视,面板工具.选定包标识(视,自身.已选),已加载)=='running')

    def 算行(自身,视图:面板视图,已加载:object,失败表:object,渲染失败表:object)->object:
        '把一行这一轮要显示与执行的东西收成一份'
        #选中包、活动运行和它们的包元
        插件=视图.插件标识
        列出=视图.列出
        活动=视图.活动
        选中包=面板工具.选定包标识(视图,自身.已选)
        选中元=None
        if 列出 is not None and 选中包 is not None:
            选中元=状态工具.查找包元(列出,选中包)
        活动运行=None if 列出 is None else 列出.活动运行
        活动元=None
        if 活动运行 is not None:
            活动元=状态工具.查找包元(列出,活动运行.包标识)
        最近=None if 列出 is None else 列出.最近运行
        #审批号优先活动阶段，否则看最近一次运行
        等待=None
        活动阶段=None if 活动 is None else 活动.阶段
        if 活动阶段=='awaiting-approval':
            等待=活动.请求标识
        elif 最近 is not None and 最近.状态=='awaiting-approval':
            等待=最近.审批请求标识
        #忙、下一包、多包下拉和正在跑的另一版本
        状态=面板工具.面板可见状态(视图,选中包,已加载)
        忙=(插件 in 自身.待定) or 活动阶段=='orchestrating'
        当前包=None if 列出 is None else 列出.当前包标识
        下一包=None
        if 列出 is not None:
            候选=列出.下一包标识
            if 候选 is not None and 候选!=当前包:
                下一包=候选
        包项=None
        if 列出 is not None and len(列出.包列表)>1 and 选中包 is not None:
            包项=tuple((包.包标识,包.名称) for 包 in 列出.包列表)
        活动版本=None
        if 活动元 is not None and 活动元.包标识!=选中包:
            活动版本=(活动元.名称,活动元.包标识)
        宿主失败=None
        if 最近 is not None and 最近.状态=='failed':
            宿主失败=最近
        运行模式='run'
        if 列出 is not None and 当前包 is not None and 选中包!=当前包:
            运行模式='update'
        #渲染失败句和这一行自己的动作错误
        渲染=自身.找渲染失败(渲染失败表,插件)
        渲染槽=None
        渲染句=None
        渲染已恢复=False
        if 渲染 is not None:
            渲染槽=str(渲染.槽)
            渲染已恢复=渲染.已恢复 is True
            前='{slot} 渲染失败，已恢复默认界面：' if 渲染已恢复 else '{slot} 渲染失败：'
            渲染句=前.replace('{slot}',渲染槽)+' '+str(渲染.消息)
        动作错=None
        if 插件 in 自身.动作错误:
            动作错=str(自身.动作错误[插件])
        #名称和用途：选中包优先，否则用待审批活动上的
        名称=插件
        if 选中元 is not None and 选中元.名称 is not None:
            名称=选中元.名称
        elif 活动阶段=='awaiting-approval' and 活动.名称 is not None:
            名称=活动.名称
        用途=''
        if 选中元 is not None and 选中元.用途 is not None:
            用途=选中元.用途
        elif 活动阶段=='awaiting-approval' and 活动.用途 is not None:
            用途=活动.用途
        #点的颜色按忙、待接、空闲、在跑、待审批
        点态='error'
        if 忙 or 状态=='client-pending':
            点态='ongoing'
        elif 状态=='idle':
            点态='idle'
        elif 状态=='running':
            点态='done'
        elif 状态=='awaiting-approval':
            点态='warning'
        #没在等审批时，按包和运行是否对得上决定按钮
        return 行事实(
            插件=插件,
            列出=列出,
            活动=活动,
            选中包=选中包,
            选中元=选中元,
            活动运行=活动运行,
            活动元=活动元,
            会话=None if 列出 is None else 列出.会话标识,
            名称='' if 名称 is None else str(名称),
            用途='' if 用途 is None else str(用途),
            状态=状态,
            点态=点态,
            等待=等待,
            忙=忙,
            运行模式=运行模式,
            当前包=当前包,
            下一包=下一包,
            包项=包项,
            活动版本=活动版本,
            失败句=自身.失败文(自身.找运行错误(失败表,插件)),
            宿主句=None if 宿主失败 is None else (
                str(宿主失败.错误消息)+' ('+str(宿主失败.错误阶段)+')'),
            动作错=动作错,
            渲染句=渲染句,
            渲染槽=渲染槽,
            渲染已恢复=渲染已恢复,
            可以启动=(等待 is None and 列出 is not None and 选中包 is not None and 活动运行 is None),
            可以换包=(等待 is None and 列出 is not None and 活动运行 is not None
                and 选中包!=活动运行.包标识 and 选中元 is not None),
            可以再接=(等待 is None and 列出 is not None and 活动运行 is not None
                and 状态=='client-pending' and 活动元 is not None and 选中包==活动运行.包标识),
            可以停=(等待 is None and 列出 is not None and 活动运行 is not None),
            可以移=(等待 is None and 列出 is not None),
            可过渡=(等待 is None and 下一包 is not None and 列出 is not None),
        )

    def 找活动(自身,活动表:object,插件标识:object)->object:
        '在活动表里找这个插件'
        for 候选 in 活动表:
            if 候选.插件标识==插件标识:
                return 候选
        return None

    def 找运行错误(自身,失败表:object,插件标识:object)->object:
        '在运行错误表里找这个插件'
        for 候选 in 失败表:
            if 候选.插件标识==插件标识:
                return 候选
        return None

    def 找渲染失败(自身,渲染失败表:object,插件标识:object)->object:
        '在渲染失败表里找这个插件'
        for 候选 in 渲染失败表:
            if 候选.插件标识==插件标识:
                return 候选
        return None

    def 失败文(自身,失败:object)->str|None:
        '把错误对象收成一句；没有错误则为 None'
        if 失败 is None:
            return None
        return str(失败.消息)+' ('+str(失败.原因)+')'
