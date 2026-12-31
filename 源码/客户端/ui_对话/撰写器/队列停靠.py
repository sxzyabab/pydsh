'队列停靠：排队消息的列表、内联编辑与逐条动作。整棵描述按快照算'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,li,span,ul
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 文本度量工具
lazy from ...ui_基础界面组件 import 文件类型字形
lazy from ...ui_基础界面组件 import 内联编辑器
lazy from ...ui_渲染器 import 页面节点工具
lazy from .样式_队列停靠 import 样式模块,所有样式

__all__=['队列停靠','发送中提示','所有样式']

投影变了='session/projections-invalidated'#投影集合广播
会话变了='session/view-invalidated'#界面会话广播


class 发送中提示(span):
    '队列里「发送中…」的状态提示。头部与待发行共用'
    def __init__(自身):
        super().__init__({'class':'status','data-dsh-css':样式模块,'role':'status'},'发送中…')


@数据类(frozen=True)
class 队列编辑:
    '一条排队消息正在被内联编辑'
    标识:object
    文本:str


@数据类(frozen=True)
class 队列规格:
    '''队列停靠这一轮要画的东西。
    行与待发都来自收件箱与会话快照，行数是两者之和；
    列表可见在只有一条或已经展开时才成立。'''
    行:tuple
    待发:tuple
    运行:bool
    可改:bool
    行数:int
    列表可见:bool


class 队列内容工具:
    '队列条目的纯操作：可编辑文本与带引用的附件'

    @staticmethod
    def 纯文本(内容:object)->str|None:
        '全是文本块才可编辑'
        if not isinstance(内容,list):
            return None
        for 块 in 内容:
            if not isinstance(块,dict) or 块.get('type')!='text':
                return None
        return ''.join(块.get('text') or '' for 块 in 内容)

    @staticmethod
    def 附件(内容:object)->list:
        '带引用的图片和文件。没有引用的图片块跳过'
        出=[]
        if not isinstance(内容,list):
            return 出
        for 块 in 内容:
            if not isinstance(块,dict):
                continue
            if 块.get('type')=='image' and isinstance(块.get('attachment'),dict):
                出.append({'type':'image','attachment':块['attachment']})
            if 块.get('type')=='file' and isinstance(块.get('attachment'),dict):
                出.append({'type':'file','attachment':块['attachment']})
        return 出


class 队列停靠(组件):
    '一条直接展开。多条默认收成计数。空队列藏起'
    __样式表__=所有样式
    必需份额=('投影','会话','renderFactorySlot')
    __监听事件__=(投影变了,会话变了)#收件箱或会话变了就换这一棵

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存本地状态，不建节点'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.收起=True
        自身.编辑=None
        自身.忙=None

    def 读行(自身)->tuple:
        '收件箱 next-turn 去掉已经进转录的提交'
        属性=自身.属性
        会话=属性['会话'].读快照()
        收件=属性['投影'].面('inbox').取快照()
        待定提交=会话.待提交 or []
        行表=[]
        if isinstance(收件,dict):
            行表=list(收件.get('next-turn') or [])
        已进=set()
        for 项 in 待定提交:
            if 项.get('placement')=='transcript':
                已进.add(项.get('requestId'))
        if len(已进)>0:
            留下=[]
            for 行 in 行表:
                源=行.get('source') or {}
                if 源.get('kind')=='user' and 源.get('rpcId') in 已进:
                    continue
                留下.append(行)
            行表=留下
        已收=set()
        for 行 in 行表:
            源=行.get('source') or {}
            if 源.get('kind')=='user' and 源.get('rpcId') is not None:
                已收.add(源['rpcId'])
        待发=[项 for 项 in 待定提交 if 项.get('placement')=='queued' and 项.get('requestId') not in 已收]
        return 行表,待发

    def 读规格(自身)->队列规格:
        '行、待发、能不能改与列表可见性都从两份快照算'
        行表,待发=自身.读行()
        会话=自身.属性['会话'].读快照()
        行数=len(行表)+len(待发)
        运行=会话.正在运行 is True
        子=会话.子智能体
        可改=子 is None or (isinstance(子,dict) and 子.get('address',{}).get('mode')=='continuable')
        if 自身.编辑 is not None and not any(行.get('id')==自身.编辑.标识 for 行 in 行表):
            自身.编辑=None
        展开=(not 自身.收起) or 自身.编辑 is not None or 自身.忙 is not None
        return 队列规格(
            行=tuple(行表),
            待发=tuple(待发),
            运行=运行,
            可改=可改,
            行数=行数,
            列表可见=行数==1 or 展开,
        )

    def 子组件(自身)->tuple:
        '编辑中就带一份内联编辑器'
        if 自身.编辑 is None:
            return ()
        return ((自身.编辑器标识(自身.编辑.标识),内联编辑器,{
            '初值':自身.编辑.文本,
            '标签':'编辑排队消息',
            '变更':自身.改文,
            '保存':自身.保存,
            '取消':自身.取消编辑,
        }),)

    def 编辑器标识(自身,标识:object)->str:
        '编辑同一行复用同一份编辑器，换行就重建'
        return '编辑器:'+str(标识)

    def 渲染(自身)->object:
        '一个面板，多头时带计数头；空队列只留藏起来的壳'
        规格=自身.读规格()
        属性={'class':'dock','data-dsh-css':样式模块,'data-queue-dock':''}
        if 规格.行数==0:
            属性['hidden']=True
            return div(属性)
        面板子=[]
        if 规格.行数>1:
            面板子.append(自身.画头(规格))
        列表属性={'class':'list','data-dsh-css':样式模块}
        if not 规格.列表可见:
            列表属性['hidden']=True
        列表子=[]
        if 规格.列表可见:
            for 行 in 规格.行:
                列表子.append(自身.画行(行,规格))
            for 提交 in 规格.待发:
                列表子.append(自身.画待发(提交,规格))
        面板子.append(ul(列表属性,*列表子))
        return div(属性,div({'class':'panel','data-dsh-css':样式模块},*面板子))

    def 画头(自身,规格:队列规格)->object:
        '展开箭头、计数与发送中状态'
        属性={
            'type':'button',
            'class':'header',
            'data-dsh-css':样式模块,
            'aria-expanded':'true' if 规格.列表可见 else 'false',
            '被点击时':自身.切换,
        }
        if 自身.编辑 is not None or 自身.忙 is not None:
            属性['disabled']=True
        子=[span({'class':'lead','data-dsh-css':样式模块,'aria-hidden':'true'},具名图标.队列14({}))]
        子.append(span({'class':'count','data-dsh-css':样式模块},str(规格.行数)+' 条排队消息'))
        if (not 规格.列表可见) and len(规格.待发)>0:
            子.append(发送中提示())
        箭图=具名图标.下chevron14 if 规格.列表可见 else 具名图标.上chevron14
        子.append(span({'class':'chevron','data-dsh-css':样式模块,'aria-hidden':'true'},箭图({})))
        return button(属性,*子)

    def 画行(自身,行条目:dict,规格:队列规格)->object:
        '一条已入队的消息'
        条子=[]
        if 规格.行数==1:
            条子.append(span({'class':'lead','data-dsh-css':样式模块,'aria-hidden':'true'},具名图标.队列14({})))
        文本=队列内容工具.纯文本(行条目.get('content'))
        编辑中=自身.编辑 is not None and 自身.编辑.标识==行条目.get('id')
        if 编辑中:
            坑=自身.取坑(自身.编辑器标识(行条目.get('id')))
            if 坑 is not None:
                条子.append(坑)
        else:
            片盒子=[]
            for 片 in 队列内容工具.附件(行条目.get('content')):
                if 片['type']=='image':
                    片盒子.append(span({'class':'thumb','data-dsh-css':样式模块,'aria-hidden':'true'}))
                else:
                    片盒子.append(自身.文件片(片['attachment']))
            if len(片盒子)>0:
                条子.append(span({'class':'attachments','data-dsh-css':样式模块},*片盒子))
            原文=''.join(块.get('text') or '' for 块 in (行条目.get('content') or []) if isinstance(块,dict) and 块.get('type')=='text')
            预览=页面节点工具.收集节点(自身.属性['renderFactorySlot']('conversation.user.text',{
                'text':原文,
                'facts':{'collapseWhitespace':True,'trimWhitespace':True},
                'interactive':False,
                'ellipsis':True,
            },{'key':行条目.get('id')}))#一行一份，键跟着队列行走
            条子.append(span({'class':'preview','data-dsh-css':样式模块},*预览))
        if 规格.可改:
            条子.append(自身.画动作(行条目,文本,编辑中,规格.运行))
        return li({'class':'row','data-dsh-css':样式模块},*条子)

    def 文件片(自身,附件:dict)->object:
        '文件名和大小'
        标签='排队文件 '+('' if 附件.get('name') is None else str(附件.get('name')))
        return span({
            'class':'file',
            'data-dsh-css':样式模块,
            'aria-label':标签,
            'title':附件.get('name') or '',
        },
            span({'class':'fileIcon','data-dsh-css':样式模块,'aria-hidden':'true'},
                文件类型字形(路径=附件.get('name') or '',尺寸=16)),
            span({'class':'fileName','data-dsh-css':样式模块},附件.get('name') or ''),
            span({'class':'fileSize','data-dsh-css':样式模块},文本度量工具.文件大小文本(附件.get('bytes') or 0)),
        )

    def 画动作(自身,行条目:dict,文本:str|None,编辑中:bool,运行:bool)->object:
        '编辑、删除、插话，或保存与取消'
        子=[]
        if 编辑中:
            子.append(自身.图标钮('保存排队消息',具名图标.勾14,自身.保存,自身.忙 is not None or 自身.编辑.文本.strip()==''))
            子.append(自身.图标钮('取消编辑',具名图标.关闭填14,自身.取消编辑,自身.忙 is not None))
        else:
            子.append(自身.图标钮('编辑排队消息',具名图标.编辑16,自身.编辑这条(行条目,文本),自身.忙 is not None or 文本 is None,
                '包含非文本内容，暂不支持编辑' if 文本 is None else None))
            子.append(自身.图标钮('删除排队消息',具名图标.垃圾桶16,自身.删除这条(行条目),自身.忙 is not None))
            子.append(自身.图标钮('插话发送',具名图标.发送16,自身.插话这条(行条目),自身.忙 is not None or not 运行,
                None if 运行 else '仅运行中可插话发送'))
        return div({'class':'actions','data-dsh-css':样式模块},*子)

    def 图标钮(自身,标签:str,图标:object,点击回调:可调用,禁用:bool,说明:str|None=None)->object:
        '带无障碍名的动作钮。说明写在 title 上，由浏览器给原生提示'
        属性={
            'type':'button',
            'class':'action',
            'data-dsh-css':样式模块,
            'aria-label':标签,
            'title':标签 if 说明 is None else 说明,
            '被点击时':点击回调,
        }
        if 禁用:
            属性['disabled']=True
        return button(属性,图标({'size':14}))

    def 画待发(自身,提交:dict,规格:队列规格)->object:
        '本地回声，动作先禁用'
        条子=[]
        if 规格.行数==1:
            条子.append(span({'class':'lead','data-dsh-css':样式模块},具名图标.队列14({})))
        预览=页面节点工具.收集节点(自身.属性['renderFactorySlot']('conversation.user.text',{
            'text':提交.get('text') or '',
            'facts':{'collapseWhitespace':True,'trimWhitespace':True},
            'interactive':False,
            'ellipsis':True,
        },{'key':'pending'}))#待发回显只有一条，固定键
        条子.append(span({'class':'preview','data-dsh-css':样式模块},*预览))
        条子.append(发送中提示())
        if 规格.可改:
            钮子=[]
            for 标签,图标 in (('编辑排队消息',具名图标.编辑16),('删除排队消息',具名图标.垃圾桶16),('插话发送',具名图标.发送16)):
                钮子.append(button({
                    'type':'button',
                    'class':'action',
                    'data-dsh-css':样式模块,
                    'aria-label':标签,
                    'title':'发送中…',
                    'disabled':True,
                },图标({'size':14})))
            条子.append(div({'class':'actions','data-dsh-css':样式模块},*钮子))
        return li({'class':'row pendingRow','data-dsh-css':样式模块,'data-submission-echo':''},*条子)

    def 切换(自身,事件:object=None):
        '展开或收起多条队列'
        自身.收起=not 自身.收起
        自身.刷新()

    def 编辑这条(自身,行条目:dict,文本:str|None)->可调用:
        '纯文本才进入编辑'
        def 开始编辑(事件:object=None):
            '记下这一行的草稿并换出编辑器'
            if 文本 is None:
                return
            自身.编辑=队列编辑(标识=行条目.get('id'),文本=文本)
            自身.刷新()
        return 开始编辑

    def 删除这条(自身,行条目:dict)->可调用:
        '删掉这一条'
        def 删除(事件:object=None):
            '动作失败由 执行 通知'
            自身.执行(行条目.get('id'),{'kind':'remove'},'删除失败：这条消息可能已经开始发送。')
        return 删除

    def 插话这条(自身,行条目:dict)->可调用:
        '插话发送这一条'
        def 插话(事件:object=None):
            '动作失败由 执行 通知'
            自身.执行(行条目.get('id'),{'kind':'steer'},'插话发送失败，请重试。')
        return 插话

    def 改文(自身,草稿文本:str):
        '编辑框里的草稿'
        if 自身.编辑 is None:
            return
        自身.编辑=队列编辑(标识=自身.编辑.标识,文本=草稿文本)

    def 取消编辑(自身,事件:object=None):
        '丢掉这次编辑'
        自身.编辑=None
        自身.刷新()

    def 保存(自身,事件:object=None):
        '把纯文本写回队列'
        if 自身.编辑 is None or 自身.编辑.文本.strip()=='':
            return
        if 自身.执行(自身.编辑.标识,{'kind':'edit','content':[{'type':'text','text':自身.编辑.文本}]},'编辑失败：这条消息可能已经开始发送。'):
            自身.编辑=None
            自身.刷新()

    def 执行(自身,项标识:object,动作:dict,失败文:str)->bool:
        '更新队列。失败用中文通知并继续抛出'
        自身.忙=项标识
        try:
            自身.属性['updateQueue'](项标识,动作)
        except Exception:
            自身.属性['notify']('error',失败文)
            自身.忙=None
            自身.刷新()
            raise
        自身.忙=None
        return True
