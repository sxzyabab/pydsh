'槽登记：根、体、会话、页眉、栏，以及主槽的挂载顺序'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...上下文.文件引用 import 文件提及工具,文件引用候选
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from ..ui_基础界面组件 import 具名图标
lazy from .异常 import 不支持图片媒体类型, 对话错误
lazy from .骨架.会话根 import 会话根
lazy from .骨架.会话体 import 会话体
lazy from .骨架.会话面板 import 会话面板
lazy from .骨架.会话报头 import 会话报头
lazy from .骨架.会话 import 会话, 会话页眉
lazy from .撰写器.输入栏 import 输入栏
lazy from .服务 import 会话控制器

__all__=['槽登记面']

class 槽登记面:
    '把会话装配的全部槽登记上去'

    def 登记文件动作(自身,范围:object):
        '等 commandUi 后登记 file 动作'
        槽=自身.槽
        枢纽=自身.枢纽
        命令面=范围.get('commandUi')
        def 挂文件()->object:
            '回形针打开文件选择'
            def 文件标签()->str:
                '文件动作的显示名'
                return '文件'
            def 可用(会话:dict)->bool:
                '撰写器是否接受文件'
                return 枢纽.canPickFiles(会话['sessionId'])
            def 执行(会话:dict):
                '打开文件选择'
                枢纽.pickFiles(会话['sessionId'])
            return 命令面.register({
                'name':'file',
                'label':文件标签,
                'icon':具名图标.回形针16,
                'available':可用,
                'ui':{'kind':'action','run':执行},
            })
        范围.effect(挂文件,'ui-conversation: File action')

    def 根注入(自身,会话标识:str|None,*位置参数:object)->dict:
        '会话服务对象、阻断源，以及切换工作区前迁移草稿'
        枢纽=自身.枢纽
        工作区导航=自身.工作区导航
        def 选定工作区(工作区标识:object):
            '打开前把草稿和附件带到下一会话'
            def 打开前(下一标识:str):
                '跨会话迁移。拒收附件就停下'
                if 会话标识 is not None and 下一标识!=会话标识:
                    旧=枢纽.shell(会话标识)
                    草稿=旧.draftSnapshot
                    附件=旧.snapshot.附件标识
                    新=枢纽.shell(下一标识)
                    if len(附件)==0 or 新.addAttachments(附件):
                        if 自身.会话面.binding(下一标识) is None:
                            raise 对话错误('ui-conversation: session "'+str(下一标识)+'" resolved no binding')
                        自身.具体会话().rebindDraftFiles(下一标识,附件)
                        if 草稿.文本!='':
                            新.setDraft(草稿)
                            旧.setDraft('')
                        if len(附件)>0:
                            for 标识 in 附件:
                                旧.removeAttachment(标识)
            工作区导航.openWorkspace(工作区标识,打开前)
        面=自身.计算会话面(会话标识)
        面['会话面']=自身.会话面
        面['阻断源']=None if 会话标识 is None else 自身.阻断表.取阻断(会话标识)
        面['selectWorkspace']=选定工作区
        return 面

    def 体注入(自身,会话标识:str|None,*位置参数:object)->dict:
        '会话体要的整份服务对象：会话、工作区、输入与状态'
        根=自身.根注入(会话标识)
        根['工作区']=自身.工作区导航.工作区
        根['uiSession']=自身.上下文.uiSession
        if 会话标识 is not None:
            根['输入壳']=自身.枢纽.shell(会话标识)
        return 根

    def 登记根(自身)->object:
        'main.conversation 只声明页眉子槽'
        return 自身.槽.register({
            'name':'main.conversation',
            'children':{'conversation.header':{'kind':'single','scope':'session-maybe'}},
            'inject':自身.根注入,
        },会话根)

    def 登记体(自身)->object:
        '内容工厂。子槽含会话、链、栏、停靠和英雄'
        return 自身.槽.registerFactory({
            'name':'conversation.content',
            'scope':'session-maybe',
            'children':{
                'conversation.session':{'kind':'single','scope':'session'},
                'conversation.composer':{'kind':'chain','scope':'session'},
                'conversation.composer.bar':{'kind':'single','scope':'session-maybe'},
                'conversation.input.dock':{'kind':'list','scope':'session'},
                'conversation.hero.brand.mark':{'kind':'single','scope':'root'},
                'conversation.hero.workspace':{'kind':'single','scope':'root'},
                'conversation.hero.agentPreset':{'kind':'single','scope':'session-maybe'},
                'conversation.hero.options':{'kind':'list','scope':'session'},
            },
            'slots':{'views':{'scope':'session'},'widthControls':{'scope':'root'}},
            'inject':自身.体注入,
        },会话体)

    def 登记会话(自身)->object:
        '严格会话体。视图环和检视'
        枢纽=自身.枢纽
        def 注入(会话标识:str,*位置参数:object)->dict:
            '打开视图、检视调用和草稿持久化。存储里恢复上次选择的视图'
            实例=自身.取会话存储(会话标识)
            自身.视图偏好[会话标识]=实例
            自身.激活视图(会话标识,实例.读快照().视图)
            def 打开视图(视图:object,焦点:object):
                '视图已登记才激活并记下焦点'
                if not any(页['id']==视图 for 页 in 自身.视图页签()):
                    return
                自身.激活视图(会话标识,视图)
                实例.打开视图(视图,焦点)
            def 绑定草稿持久化(写出:可调用)->可调用:
                '把草稿写出接到这个会话的壳'
                return 枢纽.shell(会话标识).bindDraftPersistence(写出)
            面=自身.计算会话面(会话标识)
            return {
                '视图存储':自身.视图存储,
                '视图定义':自身.界面.views,
                '会话':面['会话'],
                '对话绑定':面['对话绑定'],
                '投影':面['投影'],
                '存储':实例,
                'bindDraftPersistence':绑定草稿持久化,
                'openView':打开视图,
            }
        return 自身.槽.register({
            'name':'conversation.session',
            'children':{'conversation.view':{'kind':'list','scope':'session'}},
            'inject':注入,
        },会话)

    def 页眉注入(自身,会话标识:str|None,*位置参数:object)->dict:
        '会话报头与页眉共用的服务对象'
        return 自身.会话面共(会话标识)

    def 登记页眉(自身)->object:
        '常驻页眉。前导和会话页眉'
        return 自身.槽.register({
            'name':'conversation.header',
            'children':{
                'conversation.header.leading':{'kind':'single','scope':'root'},
                'conversation.session.header':{'kind':'single','scope':'session'},
            },
            'inject':自身.页眉注入,
        },会话报头)

    def 登记会话页眉(自身)->object:
        '谱系、动作、工具和角标。谱系是 single'
        def 注入(会话标识:str,动作:object,*位置参数:object)->dict:
            '视图环、打开会话和选择视图'
            实例=自身.取会话存储(会话标识)
            def 选择(视图:object):
                '激活并写入存储'
                自身.激活视图(会话标识,视图)
                实例.设视图(视图)
            def 打开会话(标识:object)->object:
                '打开另一个会话'
                return 自身.工作区导航.openSession(标识)
            return {
                '存储':实例,
                '视图存储':自身.视图存储,
                '会话面':自身.会话面,
                'open':打开会话,
                'selectView':选择,
            }
        return 自身.槽.register({
            'name':'conversation.session.header',
            'children':{
                'conversation.session.header.lineage':{'kind':'single','scope':'session'},
                'conversation.session.header.actions':{'kind':'list','scope':'session'},
                'conversation.session.header.utilities':{'kind':'list','scope':'session'},
                'conversation.session.header.corner':{'kind':'single','scope':'session'},
            },
            'inject':注入,
        },会话页眉)

    def 栏注入(自身,会话标识:str|None,动作:object,窗口:object=None)->dict:
        '键盘、加文件、停止和这一会话的服务对象'
        枢纽=自身.枢纽
        #没有会话时只交共享服务，输入动作留空
        if 会话标识 is None:
            return {
                'keyboard':None,
                'addFiles':None,
                'removeAttachment':None,
                'resolveDraftAttachments':None,
                'retryFileUpload':None,
                'toggleCommandMenu':None,
                'stop':None,
                '停止快捷存储':自身.停止快捷存储,
                '提交':自身.提交,
                '上传':自身.具体会话(),
                '输入枢纽':枢纽,
            }
        #有会话时接上壳、初始草稿和宿主路径桥
        控制器=自身.具体会话()
        初始草稿=自身.取会话存储(会话标识).读快照().草稿
        if 初始草稿.是空白():
            初始草稿=None
        壳=枢纽.shell(会话标识,初始草稿)
        触发=枢纽.inputTriggers(会话标识)
        if 窗口 is None:
            raise 对话错误('输入栏没有所属的页面')
        桥=getattr(窗口,'__DSH_HOST_PATHS__',None)
        def 加文件(文件列:list,目录:set|None=None)->str|None:
            '图片进草稿，有宿主路径的文件写成引用'
            if 目录 is None:
                目录=set()
            #会话不可用或正在提交时直接拒绝
            if 自身.会话面.binding(会话标识) is None:
                return '会话不可用，无法上传文件'
            快照=壳.snapshot
            if 快照.阶段=='adjudicating' or 快照.阶段=='submitting':
                return '当前无法添加文件或图片'
            上传=[]
            引用=[]
            摘要=自身.会话面.list.取快照()['byId'].get(会话标识)
            工作目录=None if 摘要 is None else 摘要.get('cwd')
            #每个文件按目录、图片或路径引用分流
            for 文件 in 文件列:
                是目录=文件 in 目录
                if 桥 is None and 是目录:
                    return '只有桌面端支持添加文件夹，浏览器里请添加单个文件'
                路径=''
                if 桥 is not None:
                    路径=桥.pathFor(文件)
                if 是目录 and 路径=='':
                    return '无法获取文件夹路径，请重新拖入'
                if 路径=='' or ((not 是目录) and 会话控制器.是图片媒体类型(文件.type)):
                    上传.append(文件)
                    continue
                相对=工作区路径工具.相对化到工作目录(路径,工作目录)
                提及=文件提及工具.格式化文件提及(文件引用候选(相对+'/' if 是目录 else 相对,'file'),False)
                if 提及 is None:
                    return '路径含有无法引用的字符，请改名后再试'
                标签=工作区路径工具.工作区标题自(路径) or 文件.name
                引用.append({
                    'source':'reference',
                    'ref':提及,
                    'label':标签+'/' if 是目录 else 标签,
                    'appearance':'folder' if 是目录 else 'file',
                    'clipboardText':提及,
                })
            #草稿没挂上壳时交回原因，不留下半截附件
            try:
                草稿列=控制器.createDrafts(会话标识,上传,窗口,壳.发布)
                标识列=[项['id'] for 项 in 草稿列]
                if not 壳.addFiles(引用,标识列):
                    控制器.releaseDraftAttachments(草稿列)
                    return '当前无法添加文件或图片'
                return None
            except 不支持图片媒体类型:
                return '仅支持 PNG、JPG、WebP、GIF 格式的图片'
            except Exception as 错误:
                return str(错误)
        def 摘附件(标识:str):
            '壳收下之后再释放草稿'
            if 壳.removeAttachment(标识):
                控制器.releaseDraftAttachment(标识)
        def 重试(标识:str):
            '绑定还在才重试上传'
            if 自身.会话面.binding(会话标识) is not None:
                控制器.retryFileUpload(会话标识,标识)
        def 切菜单(选区:dict):
            '先关弹层再切换 command 源'
            壳.dismissPopup()
            快照=壳.snapshot
            壳前=快照.草稿[:选区['start']].strip()
            触发.toggleSource('command',{
                'trigger':'/',
                'query':'',
                'quoted':False,
                'position':'leading' if 壳前=='' else 'inline',
                'span':{**选区,'draftRev':快照.修订},
            })
        def 解析草稿附件(标识列:list)->list:
            '草稿标识换成附件'
            return 控制器.resolveDraftAttachments(标识列)
        def 停止这个会话():
            '栏上的停止钮'
            return 自身.停止(会话标识)
        #动作闭包齐了，连同会话面一起交回
        面=自身.计算会话面(会话标识)
        return {
            'keyboard':壳,
            'addFiles':加文件,
            'removeAttachment':摘附件,
            'resolveDraftAttachments':解析草稿附件,
            'retryFileUpload':重试,
            'toggleCommandMenu':None if 触发 is None else 切菜单,
            'stop':停止这个会话,
            '输入壳':壳,
            '会话':面['会话'],
            '投影':面['投影'],
            '停止快捷存储':自身.停止快捷存储,
            '提交':自身.提交,
            '上传':控制器,
            '输入枢纽':枢纽,
        }

    def 登记栏(自身)->object:
        '撰写器栏。无会话时不交输入壳与会话，订阅仍按事实名交'
        def 注入(会话标识:str|None,动作:object,窗口:object=None)->dict:
            '键盘、加文件、停止和这一会话的服务对象'
            return 自身.栏注入(会话标识,动作,窗口)
        return 自身.槽.register({
            'name':'conversation.composer.bar',
            'children':{
                'conversation.input.attachments':{'kind':'single','scope':'session-maybe'},
                'conversation.input.overlay':{'kind':'list','scope':'session'},
                'conversation.input.permission':{'kind':'single','scope':'session'},
                'conversation.input.left':{'kind':'list','scope':'session'},
                'conversation.input.plan':{'kind':'single','scope':'session'},
                'conversation.input.right':{'kind':'list','scope':'session'},
                'conversation.input.model':{'kind':'single','scope':'session'},
                'conversation.input.activity':{'kind':'single','scope':'session'},
                'conversation.composer.dock':{'kind':'list','scope':'session'},
            },
            'inject':注入,
        },输入栏)

    def 挂主(自身):
        'main 洞就绪后按序登记面板和子槽'
        yield 自身.槽.register({
            'name':'main',
            'key':'conversation',
            'children':{'main.conversation':{'kind':'single','scope':'session-maybe'}},
        },会话面板)
        yield 自身.登记根()
        yield 自身.登记体()
        yield 自身.登记会话()
        yield 自身.登记页眉()
        yield 自身.登记会话页眉()
        yield 自身.登记栏()
