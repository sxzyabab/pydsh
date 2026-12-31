'撰写器栏：整棵描述由当前快照算出，输入、通知与各槽位都写在描述里'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,input,text
lazy from ...ui_基础界面组件 import path,rect,svg
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_渲染器 import 页面节点工具
lazy from ..输入.提交策略 import 提交策略工具
lazy from .图像标签 import 图像标签工具
lazy from .输入栏附件 import 输入栏附件
lazy from .上下文仪表 import 上下文仪表
lazy from ..骨架.样式_输入栏 import 样式模块,所有样式

__all__=['输入栏','所有样式']

输入变了='conversation/input-changed'#输入壳广播
通知变了='conversation/notice-changed'#输入壳广播
提交变了='conversation/busy-enter-changed'#提交策略广播
停止变了='conversation/stop-shortcut'#停止快捷键存储广播
菜单变了='input-trigger/changed'#输入触发源广播
会话变了='session/view-invalidated'#界面会话广播
投影变了='session/projections-invalidated'#投影集合广播
上传变了='conversation/uploads-changed'#上传状态表广播

发送箭头='M8.3125 0.980183C8.66767 1.0531 8.97902 1.20418 9.2627 1.43233C9.48724 1.61297 9.73029 1.85793 9.97949 2.10714L14.707 6.83468L13.293 8.24874L9 3.95577V15.0417H7V3.95577L2.70703 8.24874L1.29297 6.83468L6.02051 2.10714C6.26971 1.85793 6.51277 1.61297 6.7373 1.43233C6.97662 1.23986 7.28445 1.04402 7.6875 0.980183C7.8973 0.947006 8.1031 0.95516 8.3125 0.980183Z'


class 发送标记工具:
    '发送钮里的图标'

    @staticmethod
    def 发送标记(停止:bool)->object:
        '圆钮里是箭头或方块，文字只放在无障碍名称上'
        if 停止:
            形=rect({'x':'3','y':'3','width':'10','height':'10','rx':'3','fill':'currentColor'})
        else:
            形=path({'d':发送箭头,'fill':'currentColor'})
        return svg({'viewBox':'0 0 16 16','width':'16','height':'16','aria-hidden':'true'},形)

    @staticmethod
    def 读菜单开(枢纽:object,会话标识:object)->bool:
        '命令菜单正开着'
        if 会话标识 is None:
            return False
        触发=枢纽.inputTriggers(会话标识)
        if 触发 is None:
            return False
        菜单=触发.菜单
        if 菜单.get('open') is not True:
            return False
        命中=菜单.get('hit')
        return 命中 is not None and 命中.get('trigger')=='/'


@数据类(frozen=True)
class 输入栏态:
    '''撰写器栏这一轮的形状。
    占位是编辑区空时的提示；通知是栏上那一条，级别决定配色；
    槽位字段是这一轮各槽的坑，禁用位决定各钮可不可按。'''
    通知: object
    通知级别: str
    占位: str
    草稿: str
    可编辑: bool
    工作区触发: bool
    命令开: bool
    加禁用: bool
    文件禁用: bool
    工具藏: bool
    主停止: bool
    主标签: str
    主禁用: bool
    叠层槽: tuple
    配件: tuple
    附件槽: tuple
    模式槽: tuple
    左槽: tuple
    右槽: tuple
    模型槽: tuple
    活动槽: tuple
    坞槽: tuple


class 输入栏(输入栏附件, 组件):
    '撰写器栏。没有会话时同一棵树变成工作区触发器'
    __样式表__=所有样式
    必需份额=('提交','上传','输入枢纽','renderSlot')
    __监听事件__=(输入变了,通知变了,提交变了,停止变了,菜单变了,会话变了,投影变了,上传变了)#输入、通知、菜单、会话或上传变了就换自己这一棵

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '本地草稿与活动席展开态留在实例上'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.活动=False
        自身.本地稿=''
        自身.上次会话=None

    def 子组件(自身)->tuple:
        '上下文仪表由渲染器安放，仪表位只放它的坑'
        投影=自身.属性.get('投影')
        if 投影 is None:
            return ()
        return (('仪表',上下文仪表,{'投影':投影}),)

    def 渲染(自身)->object:
        '通知、卡片与停靠区三块，卡片里是叠层、配件、附件、编辑区与两排控件'
        状态=自身.读态()
        根={'class':'root','data-dsh-css':样式模块}
        #英雄改根类名；工作区触发时整张卡打开选择
        if 自身.属性.get('variant')=='hero':
            根['class']='root hero'
        卡属性={'class':'card','data-dsh-css':样式模块,'data-composer-card':''}
        if 状态.工作区触发:
            卡属性['class']='card cardWorkspaceTrigger'
            卡属性['被点击时']=自身.点击_卡片
        工具属性={'class':'tools','data-dsh-css':样式模块}
        标准属性={'class':'standardControls','data-dsh-css':样式模块}
        #活动席展开时藏起加号排和标准控件
        if 状态.工具藏:
            工具属性['hidden']=True
            标准属性['hidden']=True
        尾属性={'class':'trailing trailingActive' if 自身.活动 else 'trailing',
            'data-dsh-css':样式模块}
        return div(根,
            栏内通知(状态),
            div(卡属性,
                div({'class':'overlayAnchor','data-dsh-css':样式模块,
                    'data-composer-overlay':''},*状态.叠层槽),
                div({'class':'accessory','data-dsh-css':样式模块},*状态.配件),
                div({'class':'attachments','data-dsh-css':样式模块},*状态.附件槽),
                编辑滚动区(状态,自身.输入了,自身.键按下),
                div({'class':'row','data-dsh-css':样式模块},
                    div(工具属性,加号按钮(状态.命令开,状态.加禁用,自身.切菜单),
                        附件文件输入(状态.文件禁用,自身.选了),
                        div({'class':'modes','data-dsh-css':样式模块},*状态.模式槽),
                        *状态.左槽),
                    div(尾属性,标准属性,*状态.右槽,*状态.模型槽,*状态.活动槽,
                        发送主按钮(状态.主标签,状态.主禁用,状态.主停止,自身.主点)),
                ),
            ),
            停靠区(状态.坞槽,自身.取坑('仪表')),
        )

    def 读态(自身)->输入栏态:
        '份额与快照只在这里读一次，渲染只按它摆节点'
        属性=自身.属性
        会话标识=属性.get('sessionId')
        #换了会话就收起活动席
        if 自身.上次会话!=会话标识:
            自身.活动=False
            自身.上次会话=会话标识
        壳=属性.get('输入壳')
        输入=None if 壳 is None else 壳.读输入()
        通知=None if 壳 is None else 壳.读通知()
        忙碌=属性['提交'].读快照()
        if 忙碌 is None:
            忙碌='queue'
        命令开=发送标记工具.读菜单开(属性['输入枢纽'],会话标识)
        会话源=属性.get('会话')
        会话状态=None if 会话源 is None else 会话源.读快照()
        提示错=None if 会话状态 == None else 会话状态.提交错误
        运行中=False if 会话状态 == None else 会话状态.正在运行
        子=None if 会话状态 == None else 会话状态.子智能体
        已移除=False if 会话状态 == None else 会话状态.已经移除
        投影=属性.get('投影')
        计划=False
        计划值=投影.面('plan').取快照() if 投影 is not None else None
        #pending 而未激活，或已激活且不在 pending，才用计划占位
        if isinstance(计划值,dict):
            if 计划值.get('pending'):
                计划=not 计划值.get('active')
            else:
                计划=计划值.get('active')
        键盘=属性.get('keyboard')
        动作=属性.get('inputActions')
        活=输入 is not None and 键盘 is not None and 动作 is not None
        草稿=自身.本地稿 if 输入 is None else 输入.get('draft') or ''
        附件=[]
        if 输入 is not None and 属性.get('resolveDraftAttachments') is not None:
            附件=属性['resolveDraftAttachments'](输入.get('attachmentIds') or []) or []
        空=草稿.strip()=='' and len(附件)==0
        上传=属性['上传'].读文件上传()
        if not isinstance(上传,dict):
            上传={}
        上传中=False
        #还有文件附件没到 ready 就视为上传中
        for 项 in 附件:
            if 项.get('kind')=='file' and 上传.get(项.get('id'),{}).get('status')!='ready':
                上传中=True
        通知文,通知级别=自身.合并通知(通知,提示错,投影)
        可继续=isinstance(子,dict) and 子.get('address',{}).get('mode')=='continuable'
        父离线=可继续 and not 子.get('parentAvailable')
        惰性=属性.get('disabled')
        被挡=属性.get('blocked')
        #已移除、惰性、被挡、父级离线，或输入键盘动作缺一，就禁用
        禁用=已移除 or 惰性 or (not 活) or 被挡 is not None or 父离线
        机器忙=输入 is not None and 输入.get('phase') in ('adjudicating','submitting')
        工作区触发=惰性 and (not 已移除) and 属性.get('onRequestWorkspace') is not None
        可编辑=(活 and (not 禁用) and (not 机器忙)) or (输入 is None and (not 已移除) and 被挡 is None and not 惰性)
        可插话=子 is None or 可继续
        可插话队列=(not 禁用) and (not 机器忙) and (not 命令开) and 空 and 运行中 and 可插话 and 输入 is not None and len(输入.get('queue') or [])>0
        主停止=运行中 and 子 is None and (空 or 被挡 is not None)
        主方式=提交策略工具.解析提交方式(忙碌,运行中,'enter',可插话)
        普通稿=(not 空) and 输入 is not None and 输入.get('phase')=='plain' and not 草稿.lstrip().startswith('/')
        #停止态写停止，运行中的普通稿写排队或插话，其余写发送
        if 主停止:
            主标签='停止生成'
        elif 运行中 and 可插话 and (not 禁用) and (not 上传中) and 普通稿:
            主标签='插话发送' if 主方式=='steer' else '排队发送'
        else:
            主标签='发送消息'
        主禁用=属性.get('stop') is None if 主停止 else (空 or 禁用 or 机器忙 or 上传中)
        #外部占位优先，否则按父级离线、禁用、排队插话、计划往下挑
        占位=属性.get('placeholder')
        if 占位 is not None:
            占位=属性['placeholder']
        elif 父离线:
            占位='父会话已离线，无法继续发送；仍可停止当前运行'
        elif 禁用:
            占位='会话不可用'
        elif 可插话队列:
            占位='Cmd/Ctrl+Enter 插话发送全部排队消息'
        elif 计划:
            占位='描述你的任务以生成计划'
        else:
            占位='发消息或创建任务, / 调用指令, @ 文件或对话'
        限额=投影.面('imageLimits').取快照() if 投影 is not None else None
        放下=None
        if 限额 is not None:
            放下={'count':限额.get('maxImagesPerMessage'),
                'size':图像标签工具.大小文本(限额.get('maxImageBytes') or 0)}
        可丢=(子 is None or 可继续) and (not 禁用) and (not 机器忙) and 属性.get('addFiles') is not None
        #左右和活动要输入加会话，模型叠层权限只要会话，坞再加撰写器变体
        左槽=()
        if 输入 is not None and 会话标识 is not None:
            左槽=tuple(页面节点工具.收集节点(属性['renderSlot']('conversation.input.left',{})))
        右槽=()
        if 输入 is not None and 会话标识 is not None:
            右槽=tuple(页面节点工具.收集节点(属性['renderSlot']('conversation.input.right',{})))
        模型槽=()
        if 会话标识 is not None:
            模型槽=tuple(页面节点工具.收集节点(属性['renderSlot'](
                'conversation.input.model',{'locked':已移除 or 惰性 or (not 活)})))
        活动槽=()
        if 输入 is not None and 会话标识 is not None:
            活动槽=tuple(页面节点工具.收集节点(属性['renderSlot']('conversation.input.activity',{
                'locked':禁用,'onActiveChange':自身.活动变了})))
        坞槽=()
        if 属性.get('variant')=='composer' and 输入 is not None and 会话标识 is not None:
            坞槽=tuple(页面节点工具.收集节点(属性['renderSlot']('conversation.composer.dock',{})))
        叠层槽=()
        if 会话标识 is not None:
            叠层槽=tuple(页面节点工具.收集节点(属性['renderSlot']('conversation.input.overlay',{})))
        模式槽=()
        if 会话标识 is not None:
            模式槽=tuple(页面节点工具.收集节点(属性['renderSlot'](
                'conversation.input.permission',{'locked':禁用})))
            模式槽=模式槽+tuple(页面节点工具.收集节点(属性['renderSlot'](
                'conversation.input.plan',{'locked':禁用})))
        配件=()
        if 属性.get('accessory') is not None:
            配件=tuple(页面节点工具.收集节点(属性['accessory']))
        附件槽=tuple(页面节点工具.收集节点(属性['renderSlot']('conversation.input.attachments',{
            'attachments':附件,
            'canAcceptDrop':可丢,
            'onAddFiles':自身.绑纳入,
            'onRemoveAttachment':自身.绑移除附件,
            'uploads':上传,
            'onRetryFile':自身.绑重试文件,
            'dropLimits':放下,
        })))
        return 输入栏态(
            通知=通知文,
            通知级别=通知级别,
            占位=占位,
            草稿=草稿,
            可编辑=可编辑,
            工作区触发=工作区触发,
            命令开=命令开,
            加禁用=禁用 or 属性.get('toggleCommandMenu') is None,
            文件禁用=子 is not None,
            工具藏=自身.活动,
            主停止=主停止,
            主标签=主标签,
            主禁用=主禁用,
            叠层槽=叠层槽,
            配件=配件,
            附件槽=附件槽,
            模式槽=模式槽,
            左槽=左槽,
            右槽=右槽,
            模型槽=模型槽,
            活动槽=活动槽,
            坞槽=坞槽,
        )

    def 合并通知(自身,通知:object,提示错:object,投影:object)->tuple:
        '提示错误优先于普通通知。错误一律留在栏内那条通知里'
        if isinstance(提示错,dict):
            错误=提示错.get('error') or {}
            if 错误.get('code')=='session/writer-held':
                return ('当前会话已被占用，可能是其他正在运行的 DSH 导致的（如其他 dsh web、桌面端），请退出其他正在运行的 DSH 后重试。','error')
            if 错误.get('code') in ('session/attachment-invalid','subagent/attachment-invalid'):
                #消息在抛出处已写完整，直接显示，不再按码翻译一遍
                return (str(错误.get('message') or ''),'error')
            return (str(错误.get('message') or '')+' ('+str(错误.get('code') or '')+')','error')
        if isinstance(通知,dict):
            级别=通知.get('level') or 'info'
            return (通知.get('text') or '',级别)
        return (None,'info')

    def 点击_卡片(自身,事件:object=None):
        '整张卡打开工作区选择'
        回调=自身.属性.get('onRequestWorkspace')
        if 回调 is not None:
            回调()

    def 输入了(自身,事件:object):
        '把可编辑区的文字写回壳。还没有会话时先留在这一栏'
        节点=事件.currentTarget
        文=节点.textContent or ''#编辑区的字是用户打的
        键盘=自身.属性.get('keyboard')
        if 键盘 is not None and hasattr(键盘,'setDraft'):
            if hasattr(键盘,'绑定编辑器'):
                键盘.绑定编辑器(节点)
            键盘.setDraft(文)
            return
        自身.本地稿=文
        自身.刷新()

    def 键按下(自身,事件:object):
        '回车按忙碌回车偏好发送，Shift+回车留给换行。编辑区每一轮都是新节点，事件里现绑'
        if 事件.key!='Enter' or 事件.shiftKey==True or 事件.isComposing==True:
            return
        键盘=自身.属性.get('keyboard')
        if 键盘 is None or not hasattr(键盘,'submit'):
            return
        事件.preventDefault()
        if hasattr(键盘,'绑定编辑器'):
            键盘.绑定编辑器(事件.currentTarget)
        方式=提交策略工具.解析提交方式(自身.属性['提交'].读快照() or 'queue',False,'enter',False)
        if 事件.ctrlKey==True or 事件.metaKey==True:
            方式='steer' if 方式=='queue' else 'queue'
        键盘.submit(方式,'keyboard')

    def 切菜单(自身,事件:object=None):
        '先把焦点交回编辑器再打开命令菜单'
        键盘=自身.属性.get('keyboard')
        if 自身.属性.get('toggleCommandMenu') is None or 键盘 is None:
            return
        选区={'start':0,'end':0}
        if hasattr(键盘,'caretSpan'):
            取到=键盘.caretSpan()
            if 取到 is not None:
                选区=取到
        自身.属性['toggleCommandMenu'](选区)

    def 选了(自身,事件:object):
        '选完就清空，同一文件可以再选'
        目标=事件.currentTarget
        列表=list(目标.files or [])
        目标.value=''
        if len(列表)>0:
            自身.纳入(列表,None)

    def 主点(自身,事件:object=None):
        '停止或按忙碌回车的方式发送'
        状态=自身.读态()
        if 状态.主停止:
            if 自身.属性.get('stop') is not None:
                自身.属性['stop']()
            return
        键盘=自身.属性.get('keyboard')
        if 键盘 is None or not hasattr(键盘,'submit') or 状态.主禁用:
            return
        方式=提交策略工具.解析提交方式(自身.属性['提交'].读快照() or 'queue',True,'enter',True)
        键盘.submit(方式,'click')

    def 活动变了(自身,开:bool):
        '活动席展开时收起标准控件'
        自身.活动=开
        自身.刷新()

    def 绑纳入(自身,文件列:list,目录:set|None=None):
        自身.纳入(文件列,目录)

    def 绑移除附件(自身,标识:object):
        '有回调才移除'
        回调=自身.属性.get('removeAttachment')
        if 回调 is not None:
            回调(标识)

    def 绑重试文件(自身,标识:object):
        '有回调才重试'
        回调=自身.属性.get('retryFileUpload')
        if 回调 is not None:
            回调(标识)


class 栏内通知(div):
    '一条栏内通知。没有通知时收起高度'

    def __init__(自身,状态:输入栏态):
        属性={'class':'notice','data-dsh-css':样式模块,'role':'status'}
        if 状态.通知级别=='error':
            属性['class']='notice noticeError'
        if 状态.通知 is None:
            属性['hidden']=True
            super().__init__(属性)
            return
        super().__init__(属性,text(状态.通知))


class 编辑滚动区(div):
    '编辑区是内容可编辑盒，草稿为空时由占位层顶上来'

    def __init__(自身,状态:输入栏态,输入回调:可调用,按键回调:可调用):
        框属性={
            'class':'input',
            'data-dsh-css':样式模块,
            'role':'textbox',
            'contentEditable':'true' if 状态.可编辑 else 'false',
            'aria-label':状态.占位,
            '输入中时':输入回调,
            '键按下时':按键回调,
        }
        占位属性={'class':'placeholder','data-dsh-css':样式模块}
        if 状态.可编辑 is False or 状态.草稿!='':
            占位属性['hidden']=True
        super().__init__({
            'class':'scroll',
            'data-dsh-css':样式模块,
            'data-input-scroll':'',
        },div({'class':'grow','data-dsh-css':样式模块},
            div(占位属性,text(状态.占位)),
            div(框属性,text(状态.草稿)),
        ))


class 加号按钮(button):
    '加号按钮打开命令菜单'

    def __init__(自身,命令开:bool,加禁用:bool,点击:可调用):
        super().__init__({
            'type':'button',
            'class':'add',
            'data-dsh-css':样式模块,
            'aria-label':'添加文件或调用指令',
            'aria-haspopup':'listbox',
            'aria-expanded':'true' if 命令开 else 'false',
            'disabled':True if 加禁用 else None,
            '被点击时':点击,
        },具名图标.加号16({'size':14}))


class 附件文件输入(input):
    '隐藏的文件选择。选完这一批立刻交给附件纳入'

    def __init__(自身,文件禁用:bool,变更回调:可调用):
        super().__init__({
            'type':'file',
            'multiple':True,
            'hidden':'',
            'disabled':True if 文件禁用 else None,
            '已变更时':变更回调,
        })


class 发送主按钮(button):
    '发送或停止。图标随状态换'

    def __init__(自身,主标签:str,主禁用:bool,主停止:bool,点击:可调用):
        super().__init__({
            'type':'button',
            'class':'primary',
            'data-dsh-css':样式模块,
            'aria-label':主标签,
            'disabled':True if 主禁用 else None,
            '被点击时':点击,
        },发送标记工具.发送标记(主停止))


class 停靠区(div):
    '卡片下方的停靠槽与仪表位'

    def __init__(自身,坞槽:tuple,仪表坑:object):
        super().__init__({
            'class':'dock',
            'data-dsh-css':样式模块,
            'data-composer-dock':'',
        },div({'style':'display:contents'},*坞槽),
            div({'style':'display:contents'},*页面节点工具.收集节点(仪表坑)))
