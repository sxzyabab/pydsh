'点按录音。识别文字仍写回原来的会话草稿'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,span#采集行与不占布局的壳
lazy from pywebbridge.元素.SVG import svg
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import 按钮,按钮所有样式#麦克风、停止、取消
lazy from ...客户端.ui_基础界面组件 import 摆位规格,锚名工具#听写说明按 CSS 锚点贴在按钮上
lazy from ...客户端.ui_基础界面组件 import 状态点标记,状态点所有样式#进行中
lazy from ...客户端.ui_基础界面组件 import 提示泡样式模块 as 提示泡模块,提示泡样式表 as 提示泡样式
lazy from ...客户端.ui_基础界面组件 import (
    描边图标集,
    path,
    rect,
)#关闭和停止
lazy from ...工具.线程调度 import 线程调度器#到达最长时长的停止定时走进程内定时堆
lazy import base64
lazy from .就绪度 import 就绪变了#共享就绪广播
lazy from .故障文本 import 失败文本工具
lazy from .波形图 import 波形图
lazy from .语音输入安装对话框 import 语音输入安装对话框#还不能录时的引导
lazy from .样式_语音输入 import 样式模块,所有样式 as 语音输入所有样式
lazy from ...实验.api_语音转写 import 控制器转写请求
if 仅类型检查:
    from .就绪度 import 就绪状态

__all__=['语音输入','语音输入工具','麦克风图标']

可用阶段=('ready','standby','waking')#可以开始录音的阶段

所有样式=(*语音输入所有样式,*按钮所有样式,*状态点所有样式,*提示泡样式)#本包加三颗原语的样式


class 语音输入工具:
    '听写界面读字段与拆除采集'

    @staticmethod
    def 读取字段(对象:object,字段名:str,默认:object=None)->object:
        '字典用键，对象用同名属性'
        if 对象 is None:
            return 默认
        if isinstance(对象,dict):
            return 对象[字段名] if 字段名 in 对象 else 默认
        return getattr(对象,字段名,默认)

    @staticmethod
    def 拆录音(采集:object):
        '关闭失败不得盖住识别结果'
        try:
            采集.拆除()
        except Exception as 关闭错误:#AudioContext 关闭失败
            关闭错误=None


class 麦克风图标(svg):
    '按上游麦克风路径画出常规描边。共享图标集里没有这一只'
    def __init__(自身,边长:object):
        '描边宽固定 1，尺寸由调用方给'
        描边宽=1
        super().__init__({
            'width':str(边长),
            'height':str(边长),
            'viewBox':'0 0 16 16',
            'fill':'none',
            'stroke':'currentColor',
            'stroke-width':str(描边宽),
            'aria-hidden':'true',
        },
            rect({
                'x':str(4.5+描边宽/2),
                'y':str(1+描边宽/2),
                'width':str(7-描边宽),
                'height':str(10-描边宽),
                'rx':str((7-描边宽)/2),
            }),
            path({
                'd':'M2.35 8.675C3.075 11.3 5.2 13.125 8 13.125C10.8 13.125 12.925 11.3 13.65 8.675M8 13.125V15',
            }),
        )


class 语音输入(组件):
    '折叠时是一枚麦克风。展开后是采集、识别或重试'
    __样式表__=所有样式
    需要页面能力=True#采集工厂要真窗口，页面隐藏与 Escape 的监听走窄门面
    需要真节点=True#采集工厂要这一页的窗口
    必需份额=('就绪','createRecording','transcribe')
    __监听事件__=(就绪变了,)

    def __init__(自身,属性:dict):
        '只存阶段与采集状态，折叠按钮、波形与引导都是描述或子组件'
        super().__init__(属性)
        自身.阶段='idle'#idle、requesting、recording、transcribing、feedback
        自身.消息=''#失败或冲突说明
        自身.待插入=''#草稿冲突后留下的文字
        自身.引导开=False#还不能录时的模态
        自身.当前=None#正在进行的采集
        自身.代=0#取消后作废旧结果
        自身.会话标识=None#用来发现换了会话
        自身.已同步=False#第一次才同步
        自身.上次展开=None#上次告诉输入栏的展开态
        自身.上次回调=None#onActiveChange 换了要再通知
        自身.已通知活动=False#卸下时补一次 false
        自身.悬停=False#听写说明开着
        自身.提示锚名=锚名工具.新锚名('听写')#锚名一次算定，按钮与气泡写同一个字符串
        自身.已听页面=False#页面监听只挂一次
        自身.失焦句柄=自身.失焦#摘监听要用同一个对象

    def 读就绪(自身)->就绪状态:
        '读共享就绪快照'
        return 自身.属性['就绪'].读快照()

    def 找提供方(自身,目录:object)->object:
        '按当前选择找出提供方'
        if 目录 is None:
            return None
        标识=目录.选择.提供方标识
        for 提供方项 in 目录.提供方:
            if 提供方项.标识==标识:
                return 提供方项
        return None

    def 窗口(自身)->object:
        '页面窗口。采集工厂与可见性都只从这一处取'
        #原来从 页面能力.会话._窗口 里掏，门面不是这么用的。改声明 需要真节点，拿框架给的窗口份额。
        return 自身.属性['window']

    def 可用(自身,就绪:就绪状态|None)->bool:
        '已连接，且所选提供方处于可录阶段'
        if 就绪 is None or 就绪.已连接 is not True:
            return False
        提供方=自身.找提供方(就绪.目录)
        if 提供方 is None:
            return False
        return 提供方.准备.阶段 in 可用阶段

    def 反馈(自身,文本:str):
        '在工具栏里显示一句说明'
        自身.消息=文本
        自身.阶段='feedback'
        自身.刷新()

    def 作废采集(自身):
        '作废这一轮，并停掉还在进行的采集'
        自身.代=自身.代+1
        活动=自身.当前
        自身.当前=None
        if 活动 is None:
            return
        if 活动.get('计时') is not None:
            活动['计时']()
        语音输入工具.拆录音(活动['capture'])

    def 同步会话(自身):
        '换了会话就作废采集，并清掉这一轮的说明'
        会话=自身.属性.get('sessionId')
        if 自身.已同步 and 自身.会话标识==会话:
            return
        if 自身.已同步:
            自身.作废采集()
        自身.会话标识=会话
        自身.待插入=''
        自身.消息=''
        自身.阶段='idle'
        自身.引导开=False
        自身.悬停=False
        自身.已同步=True

    def 挂页面监听(自身):
        '页面隐藏、Escape 与窗口失焦都会取消还在录的一段。只在第一轮挂一次'
        if 自身.已听页面:
            return
        自身.已听页面=True
        能力=自身.属性['页面能力']
        能力.监听页面事件('visibilitychange',自身.可见变化)
        能力.监听页面事件('keydown',自身.按下逃逸)
        自身.窗口().addEventListener('blur',自身.失焦句柄)

    def 摘页面监听(自身):
        '卸下时摘掉这三条'
        if not 自身.已听页面:
            return
        自身.已听页面=False
        能力=自身.属性['页面能力']
        能力.摘页面事件('visibilitychange',自身.可见变化)
        能力.摘页面事件('keydown',自身.按下逃逸)
        自身.窗口().removeEventListener('blur',自身.失焦句柄)

    def 失焦(自身,事件:object=None):
        '正在录音时窗口失焦就取消'
        if 自身.当前 is not None and 自身.当前.get('phase')=='recording':
            自身.取消()

    def 可见变化(自身,事件:object=None):
        '页面隐藏时，除了正在识别，都取消'
        if (自身.窗口().document.hidden and 自身.当前 is not None and
                自身.当前.get('phase')!='transcribing'):
            自身.取消()

    def 按下逃逸(自身,事件:object):
        '有进行中的采集时，Escape 取消并阻止默认'
        if 语音输入工具.读取字段(事件,'key')=='Escape' and 自身.当前 is not None:
            if hasattr(事件,'preventDefault'):
                事件.preventDefault()
            自身.取消()

    def 按下麦克风(自身,事件:object=None):
        '按下时不要抢走草稿里的光标'
        if hasattr(事件,'preventDefault'):
            事件.preventDefault()

    def 进入(自身,事件:object=None):
        '指针停在麦克风上'
        if 自身.悬停:
            return
        自身.悬停=True
        自身.刷新()

    def 离开(自身,事件:object=None):
        '指针离开麦克风'
        if not 自身.悬停:
            return
        自身.悬停=False
        自身.刷新()

    def 取消(自身):
        '作废这一轮，收回麦克风'
        自身.作废采集()
        自身.待插入=''
        自身.消息=''
        自身.阶段='idle'
        自身.引导开=False
        自身.刷新()

    def 采集出错(自身,失败:object,轮次:int,活动:dict):
        '录音中途失败。已经在识别或换了轮次就忽略'
        if (轮次!=自身.代 or 自身.当前 is not 活动 or
                活动.get('phase')=='transcribing'):
            return
        自身.当前=None
        if 活动.get('计时') is not None:
            活动['计时']()
        自身.反馈(失败文本工具.失败文本(失败))

    def 结束(自身):
        '停止录音并识别。轮次变了就丢掉结果'
        活动=自身.当前
        if 活动 is None or 活动.get('phase')!='recording':
            return
        活动['phase']='transcribing'
        轮次=自身.代
        if 活动.get('计时') is not None:
            活动['计时']()
            活动['计时']=None
        自身.阶段='transcribing'
        自身.刷新()
        #停录并检查大小，再识别；轮次变了就丢掉
        try:
            音频=活动['capture'].停止(活动['maxDurationSeconds'])
            if 轮次!=自身.代:
                return
            if len(音频)>活动['maxAudioBytes']:
                自身.反馈('录音超过服务限制，请缩短录音后重试。')
                return
            选择=活动['selection']
            请求=控制器转写请求(base64.b64encode(音频).decode('ascii'),选择.提供方标识,选择.语言)
            #识别失败留给反馈，不让它掉进外层的停录失败
            try:
                结果=自身.属性['transcribe'](请求)
            except Exception as 错误:
                消息=str(错误)
                自身.反馈('语音识别失败：'+消息)
                return
            if 轮次!=自身.代:
                return
            文字=结果.文本
            if 文字 is None:
                文字=''
            if 文字=='':
                自身.反馈('未识别到语音')
                return
            #插不进当前草稿就留下文字
            动作=自身.属性.get('inputActions')
            插入=语音输入工具.读取字段(动作,'insertText')
            插上=False
            if callable(插入):
                插上=插入(文字,活动['span']) is True
            if 插上 is False:
                自身.待插入=文字
                自身.反馈('草稿已被修改。识别文字已保留，可在当前光标位置插入。')
                return
            自身.阶段='idle'
            自身.刷新()
        except Exception as 失败:
            语音输入工具.拆录音(活动['capture'])
            if 轮次==自身.代:
                自身.反馈(失败文本工具.失败文本(失败))
        finally:#这一轮结束就摘掉当前采集
            if 轮次==自身.代:
                自身.当前=None

    def 开始(自身):
        '取得麦克风并开始采集。到时自动停止'
        就绪=自身.读就绪()
        目录=就绪.目录
        #不能录、已锁或已有采集时直接返回
        if (目录 is None or 自身.可用(就绪) is False or
                自身.属性.get('locked') is True or 自身.当前 is not None):
            return
        #记下插入位置和上限，界面先进入 requesting
        自身.代=自身.代+1
        轮次=自身.代
        动作=自身.属性.get('inputActions')
        捕获=语音输入工具.读取字段(动作,'captureInsertion')
        跨度=捕获() if callable(捕获) else None
        活动={
            'capture':自身.属性['createRecording'](自身.窗口()),
            'span':跨度,
            'selection':目录.选择,
            'maxDurationSeconds':目录.最大时长秒,
            'maxAudioBytes':目录.最大音频字节,
            'phase':'requesting',
            '计时':None,
        }
        自身.当前=活动
        自身.消息=''
        自身.待插入=''
        自身.阶段='requesting'
        自身.悬停=False
        自身.刷新()

        def 出错(失败:object):
            '采集中途失败'
            自身.采集出错(失败,轮次,活动)

        #打开成功后进入 recording，到最长时长就停止
        try:
            活动['capture'].开始(出错)
            if 轮次!=自身.代 or 自身.当前 is not 活动:
                return
            活动['phase']='recording'
            自身.阶段='recording'
            自身.刷新()

            def 到时():
                '到达最长时长就停止并识别'
                自身.结束()

            活动['计时']=线程调度器.排期(活动['maxDurationSeconds']*1000,到时)
        except Exception as 失败:
            语音输入工具.拆录音(活动['capture'])
            if 轮次==自身.代:
                自身.当前=None
                自身.反馈(失败文本工具.失败文本(失败))

    def 点击_触发按钮(自身):
        '能录就开始，否则打开引导'
        if 自身.可用(自身.读就绪()):
            自身.开始()
            return
        自身.引导开=True
        自身.刷新()

    def 插入待定(自身):
        '草稿冲突后，按现在的光标插入留下的文字'
        动作=自身.属性.get('inputActions')
        插入=语音输入工具.读取字段(动作,'insertText')
        捕获=语音输入工具.读取字段(动作,'captureInsertion')
        跨度=捕获() if callable(捕获) else None
        if callable(插入) and 插入(自身.待插入,跨度) is True:
            自身.待插入=''
            自身.阶段='idle'
            自身.刷新()

    def 关引导(自身):
        '关掉安装或不可用模态'
        自身.引导开=False
        自身.刷新()

    def 开详情(自身):
        '关掉模态并打开语音组合包详情'
        自身.引导开=False
        打开=自身.属性.get('openSettings')
        if callable(打开):
            打开()
        自身.刷新()

    def 通知展开(自身,展开:bool):
        '展开态变了就告诉输入栏'
        回调=自身.属性.get('onActiveChange')
        if 自身.上次展开 is 展开 and 自身.上次回调 is 回调:
            return
        自身.上次展开=展开
        自身.上次回调=回调
        自身.已通知活动=True#卸下时要补 false
        if callable(回调):
            回调(展开)

    def 对话框标识(自身)->str:
        '打开态进标识：子组件不跟父级刷新，换标识才重建'
        return '对话框:'+('开' if 自身.引导开 else '关')

    def 本轮可用(自身)->tuple:
        '这一轮的就绪与可用。可用时收掉引导模态，两个入口读到的必须是同一份'
        自身.同步会话()
        就绪=自身.读就绪()
        可用=自身.可用(就绪)
        if 可用:
            自身.引导开=False
        return 就绪,可用

    def 渲染(自身)->object:
        '折叠时是一枚麦克风，展开时是采集行。引导模态由渲染器安放'
        就绪,可用=自身.本轮可用()
        自身.挂页面监听()
        自身.通知展开(自身.阶段!='idle')
        子=[自身.造触发锚(可用) if 自身.阶段=='idle' else 自身.造采集行(就绪)]
        坑=自身.取坑(自身.对话框标识())
        if 坑 is not None:
            子.append(坑)
        return span({'style':'display:contents'},*子)

    def 造触发锚(自身,可用:bool)->object:
        '折叠态：麦克风钮与贴在它上面的听写说明'
        禁用=自身.属性.get('locked') is True
        钮属性={'aria-label':'开始录音' if 可用 else '打开语音输入引导',
            '鼠标按下时':自身.按下麦克风,
            '指针进入时':自身.进入,'指针离开时':自身.离开,
            'style':'anchor-name:'+自身.提示锚名}#锚名与气泡是同一个字符串
        if 可用 is False:
            钮属性['aria-haspopup']='dialog'
        return span({'class':'triggerAnchor','data-dsh-css':样式模块},
            按钮(
                子节点=麦克风图标(18),
                尺寸='sm',
                附加类='trigger',
                禁用=禁用,
                按下=自身.点击_触发按钮,
                额外属性=钮属性,
            ),
            span({
                'class':'bubble',
                'data-dsh-css':提示泡模块,
                'role':'tooltip',
                'data-side':'top',
                'data-align':'center',
                'data-shown':'true' if 自身.悬停 and 可用 else None,
            },span({'class':'label','data-dsh-css':提示泡模块},'听写'),
                样式=摆位规格(锚点侧='top',对齐='center').定位样式(自身.提示锚名)),
        )

    def 子组件(自身)->tuple:
        '录音时一颗波形；引导模态按这一轮的状态声明'
        就绪,可用=自身.本轮可用()
        声明=[]
        if 自身.阶段=='recording':
            采集=None if 自身.当前 is None else 自身.当前.get('capture')
            声明.append(('波形',波形图,{'recording':采集,'label':'正在录音…'}))
        提供方=自身.找提供方(就绪.目录)
        要安装=(就绪.已连接 is True and 提供方 is not None and
            提供方.位置=='host-local' and
            提供方.准备.阶段=='unprepared')
        声明.append((自身.对话框标识(),语音输入安装对话框,{
            'open':自身.引导开 and 可用 is False,
            'needsInstallation':要安装,
            'onDismiss':自身.关引导,
            'onOpenDetails':自身.开详情,
        }))
        return tuple(声明)

    def 造采集行(自身,就绪:就绪状态)->object:
        '展开态：取消、波形或说明，以及停止与重试'
        关闭名='丢弃识别文字' if 自身.待插入!='' else '取消'
        行子=[按钮(
            子节点=描边图标集.关闭描边({'size':14}),
            尺寸='sm',
            附加类='roundButton',
            无障碍名=关闭名,
            按下=自身.取消,
        )]
        if 自身.阶段=='recording':
            波形坑=自身.取坑('波形')
            if 波形坑 is not None:
                行子.append(波形坑)
        else:#权限、识别或反馈
            文子=[]
            if 自身.阶段=='requesting' or 自身.阶段=='transcribing':
                文子.append(状态点标记(状态='ongoing',边长=16))
            if 自身.阶段=='feedback':
                句子=自身.消息
            elif 自身.阶段=='requesting':
                句子='请允许使用麦克风…'
            else:
                提供方=自身.找提供方(就绪.目录)
                if 提供方 is not None and 提供方.准备.阶段=='waking':
                    句子='唤醒中…'
                else:
                    句子='识别中…'
            文子.append(span({},句子))
            标题=自身.待插入 if 自身.待插入!='' else 自身.消息
            行子.append(span({
                'class':'activityMessage','data-dsh-css':样式模块,
                'role':'status','title':标题,
            },*文子))
        if 自身.阶段=='recording':
            行子.append(按钮(
                子节点=描边图标集.停止填充({'size':14}),
                尺寸='sm',
                附加类='roundButton',
                无障碍名='停止并识别',
                按下=自身.结束,
            ))
        if 自身.阶段=='feedback':#重试或插入
            if 自身.待插入!='':#有留下的文字
                行子.append(按钮(
                    子节点='插入文字',
                    尺寸='sm',
                    附加类='inlineAction',
                    按下=自身.插入待定,
                ))
            else:#再录一次
                行子.append(按钮(
                    子节点=麦克风图标(18),
                    尺寸='sm',
                    附加类='roundButton',
                    无障碍名='重新录音',
                    禁用=(自身.可用(就绪) is False or
                        自身.属性.get('locked') is True),
                    按下=自身.点击_触发按钮,
                ))
        return div({
            'class':'captureRow','data-dsh-css':样式模块,
            'data-voice-activity':自身.阶段,
        },*行子)

    def 拆除(自身):
        '卸下后取消采集、摘页面监听，并告诉输入栏已经收起'
        自身.作废采集()
        自身.摘页面监听()
        if 自身.已通知活动:
            回调=自身.属性.get('onActiveChange')
            if callable(回调):
                回调(False)
        自身.已通知活动=False
        super().拆除()
