'工作区导航服务：打开会话、新建会话、归档、置顶，以及宿主目录能力。数据全部来自内核服务'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from datetime import datetime
lazy from ...依赖.cordis import 服务
lazy from .异常 import 目录浏览错误
lazy from .树 import 浏览树工具,未分组键,扁平会话顺序键
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...宿主.目录选择器 import 目录选择器
    from ...工作区.工作区 import 工作区注册表,工作区行,工作区列表
    from ...内核.会话 import 会话存储
    from .存储 import 工作区查看存储

__all__=['工作区界面服务','最近工作区工具']


class 最近工作区工具:
    '按会话更新时间挑最近工作区'

    @staticmethod
    def 最近工作区(工作区列:tuple,摘要表:dict)->str|None:
        '最近有会话更新的工作区。都没有会话时间时用创建时间，并列保持宿主顺序'
        选中=None
        选中时间=float('-inf')
        for 工作区 in 工作区列:
            最近=float('-inf')
            for 会话号 in 工作区.会话标识:
                摘要=摘要表.get(会话号)
                if 摘要 is not None:
                    最近=max(最近,摘要['updatedAt'])
            if 最近==float('-inf'):
                原文=工作区.创建时刻
                if type(原文) is not str or 原文=='':
                    最近=float('-inf')
                else:
                    try:
                        最近=datetime.fromisoformat(原文.replace('Z','+00:00')).timestamp()*1000
                    except ValueError:
                        最近=float('-inf')
            if 选中 is None or 最近>选中时间:
                选中=工作区.标识
                选中时间=最近
        return 选中



class 工作区界面服务(服务):
    '跨插件的工作区导航与目录能力。以 uiWorkspace 登记'
    提供名='uiWorkspace'#跨插件服务名，原文不改

    def __init__(自身,上下文:上下文,目录选择器:目录选择器,工作区:工作区注册表,会话:会话存储,视图:工作区查看存储,通知:可调用):
        '工作区是内核注册表，会话是内核会话存储，视图是浏览区的查看存储写入面'
        super().__init__(上下文,自身.提供名)
        自身.目录选择器=目录选择器
        自身.工作区=工作区
        自身.会话=会话
        自身.视图=视图
        自身.通知=通知
        自身.连接中={}#每个工作区正在连接的那一次
        自身.选中={}#当前主视图的会话与子地址，页面挂载时读回
        自身.主引用=None
        自身.初始='waiting'#初选恢复的阶段
        def 监视寿命()->可调用:
            '卸下时停监视并释放主引用'
            停=自身.监视导航()
            def 拆():
                停()
                引用=自身.主引用
                自身.主引用=None
                if 引用 is not None:
                    引用.release()
            return 拆
        上下文.副作用(监视寿命,'ui-workspace: 浏览区导航与初选恢复')

    def 连接工作区(自身,工作区号:object,预设:object=None)->str:
        '复用或新建该工作区里的空白会话'
        return 自身.连接空白(工作区号,预设)

    def 连接空白(自身,工作区号:object,预设:object)->str:
        '没有预设就新建。同一工作区同一预设的重入返回同一次结果'
        目标=None
        for 项 in 自身.工作区.读列表().条目:
            if 项.标识==工作区号:
                目标=项
                break
        if 目标 is None:
            raise RuntimeError('工作区界面：没有这个工作区 '+str(工作区号))
        if 预设 is None:
            return 自身.会话.create({'workspaceId':工作区号})
        在途=自身.连接中.get(工作区号)
        if 在途 is not None and 在途['预设']==预设 and 在途['结果'] is not None:
            return 在途['结果']
        盒子={'预设':预设,'结果':None}
        自身.连接中[工作区号]=盒子
        try:
            结果=自身.在工作区创建(目标,预设)
            盒子['结果']=结果
            return 结果
        finally:
            if 自身.连接中.get(工作区号) is 盒子:
                del 自身.连接中[工作区号]

    def 在工作区创建(自身,工作区:工作区行,预设:object)->str:
        '空白且目录一致、未归档的第一条可以复用'
        归档=自身.工作区.读列表().归档会话标识
        会话快照=自身.会话.list.取快照()
        空白=None
        for 标识 in 会话快照['ids']:
            摘要=会话快照['byId'].get(标识)
            if 摘要 is None:
                continue
            if (摘要.get('blank') and 摘要.get('cwd')==工作区.路径
                    and 标识 in 工作区.会话标识
                    and 标识 not in 归档):
                空白=标识
                break
        请求={'workspaceId':工作区.标识}
        if 空白 is not None:
            请求['sessionId']=空白
        if 预设 is not None:
            请求['agentPreset']=预设
        return 自身.创建具名(请求)

    def 创建具名(自身,请求:dict)->str:
        '宿主若没用点名的空白，就刷新那条的投影，避免行上仍显示空白'
        会话号=自身.会话.create(请求)
        点名=请求.get('sessionId')
        if 点名 is not None and 点名!=会话号:
            try:
                自身.会话.refreshProjections(点名)
            except Exception as 原因:
                自身.ctx.日志.警告('工作区界面：被拒绝的空白会话投影重载失败',原因)
        return 会话号

    def 恢复空白(自身,工作区号:object,会话号:object)->str:
        '按日志里记的预设重新打开空白。预设没了就退回宿主默认'
        自身.会话.refreshProjections(会话号)
        记录=None
        绑定=自身.会话.binding(会话号)
        if 绑定 is not None:
            面=绑定.session.projections.面('agentPreset')
            记录=面() if callable(面) else 面
        请求={'workspaceId':工作区号,'sessionId':会话号}
        if type(记录) is not str:
            return 自身.创建具名(请求)
        return 自身.创建具名({**请求,'agentPreset':记录})

    def 打开会话(自身,目标:object):
        '选中会话并露出对话'
        自身.替换主(目标,True)

    def 打开工作区(自身,工作区号:object,打开前:可调用|None=None,预设:object=None):
        '连上工作区并打开会话。后来的导航可以盖掉这一次'
        try:
            会话号=自身.连接空白(工作区号,预设)
        except Exception as 错误:
            消息=错误.args[0] if len(错误.args)>0 else str(错误)
            自身.通知({'kind':'createFailed','message':消息})
            raise
        自身.替换主(会话号,True,打开前)

    def 分叉会话(自身,会话号:object,创建时:可调用|None=None)->str:
        '分叉。不改当前选中'
        子号=自身.会话.fork({'sessionId':会话号,'atSeq':None})
        if 创建时 is not None:
            创建时(子号)
        return 子号

    def 开始会话(自身,工作区号:object=None,选项:dict|None=None):
        '新建或复用空白。没有工作区时带草稿就提示，否则回到新会话'
        # 从选项里拆出预设，看要不要填草稿
        草稿=dict(选项 or {})
        预设=草稿.pop('agentPreset',None)
        草稿选项=None if 选项 is None else 草稿
        要填草稿=草稿选项 is not None and (
            草稿选项.get('prompt') is not None
            or 草稿选项.get('clearPreviousDraft') is True)
        # 没指定工作区时用当前所在，否则用最近一个
        工作区快照=自身.工作区.读列表()
        会话快照=自身.会话.list.取快照()
        当前=None if 自身.主引用 is None else 自身.主引用.sessionId
        当前工作区=None
        if 当前 is not None:
            for 项 in 工作区快照.条目:
                if 当前 in 项.会话标识:
                    当前工作区=项.标识
                    break
        最近=None
        if (工作区快照.阶段=='ready'
                and 会话快照.get('phase')=='ready'):
            最近=最近工作区工具.最近工作区(工作区快照.条目,会话快照['byId'])
        目标=工作区号
        if 目标 is None:
            目标=当前工作区 if 当前工作区 is not None else 最近
        # 没有目标就提示或回到空主视图；有目标再打开
        if 目标 is None:
            if 要填草稿:
                自身.通知({'kind':'createFailed','message':'请先选择工作区'})
                return
            自身.清空主()
            return
        try:
            if 草稿选项 is None:
                自身.打开工作区(目标,None,None)
            else:
                def 准备(标识:str):
                    '打开前把草稿填进这一条'
                    绑定=自身.会话.binding(标识)
                    if 绑定 is None:
                        自身.草稿准备失败()
                    自身.准备草稿(绑定,草稿选项)
                自身.打开工作区(目标,准备 if 要填草稿 else None,预设)
        except Exception as 原因:
            消息=原因.args[0] if len(原因.args)>0 else str(原因)
            自身.通知({'kind':'createFailed','message':str(消息)})
            自身.ctx.日志.警告('工作区界面：新建会话失败',原因)

    def 准备草稿(自身,绑定:object,选项:dict):
        '交给对话输入。没有对话或被挡住都算准备失败'
        对话=自身.ctx.获取服务('conversation',False)
        if 对话 is None:
            自身.草稿准备失败()
        if 对话.input.requestDraftInitialization(绑定,选项)=='blocked':
            自身.草稿准备失败()

    def 草稿准备失败(自身):
        '提示并抛出'
        消息='暂时无法填入草稿，请稍后重试'
        自身.通知({'kind':'createFailed','message':消息})
        raise RuntimeError(消息)

    def 归档会话(自身,会话号:object,选项:dict|None=None):
        '归档。要停运行中的工作时由宿主校验并拒绝，界面再问一次。归档的是当前会话就清空主视图'
        自身.工作区.归档会话(会话号,{} if 选项 is None else 选项)
        if 自身.主引用 is not None and 自身.主引用.sessionId==会话号:
            自身.清空主()

    def 取消归档会话(自身,会话号:object):
        '取消归档，位置回到记录里的工作区'
        自身.工作区.取消归档会话(会话号)

    def 置顶会话(自身,会话号:object):
        '宿主置顶之后，再把它写到账本最前'
        自身.工作区.钉住会话(会话号)
        快照=自身.工作区.读列表()
        工作区列=[一项.转字典() for 一项 in 快照.条目]
        列表=自身.会话.list.取快照()
        行态={
            'pinnedSessionIds':list(快照.钉住会话标识),
            'archivedSessionIds':list(快照.归档会话标识),
        }
        已入账=set()
        for 工作区 in 工作区列:
            for 成员号 in 工作区['sessionIds']:
                已入账.add(成员号)
        未分组=[]
        for 标识 in 列表['ids']:
            if 标识 in 列表['byId'] and 标识 not in 已入账:
                未分组.append(标识)
        成员={}
        for 工作区 in 工作区列:
            成员[工作区['workspaceId']]=工作区['sessionIds']
        成员[未分组键]=未分组
        成员[扁平会话顺序键]=浏览树工具.会话成员标识(列表)
        自身.视图.置顶会话顺序(
            会话号,
            [浏览树工具.会话所属组(工作区列,会话号),扁平会话顺序键],
            {'members':成员,'summaries':列表['byId'],'rowState':行态},
        )

    def 取消置顶会话(自身,会话号:object):
        '取消置顶。已保存的位置不动'
        自身.工作区.取消钉住会话(会话号)

    def 要求目录能力(自身,种类:str)->object:
        '按种类取内核目录选择能力。后端种类不符时返回 None，界面据此藏起入口'
        能力=自身.目录选择器.能力()
        return 能力 if 能力.种类==种类 else None

    def 挑选目录(自身)->object:
        '打开宿主系统选择器。取消或后端不支持时返回 None'
        能力=自身.要求目录能力('native')
        if 能力 is None:
            return None
        return 能力.选取(None)

    def 列出目录(自身,路径:str|None=None,信号:object=None)->object:
        '列一层目录。后端不支持浏览时抛目录浏览错误'
        能力=自身.要求目录能力('browse')
        if 能力 is None:
            raise 目录浏览错误('当前目录选择后端不支持浏览目录')
        return 能力.列出(路径,信号)

    def 创建目录(自身,路径:str,名称:str)->object:
        '在已有目录下建子目录。后端不支持浏览时抛目录浏览错误'
        能力=自身.要求目录能力('browse')
        if 能力 is None:
            raise 目录浏览错误('当前目录选择后端不支持创建目录')
        return 能力.创建目录(路径,名称)

    def 监视导航(自身)->可调用:
        '列表一变就核对当前选中。第一次就绪时恢复上次的会话'
        def 核对():
            '归档的当前选中先清掉。还在等待时才做初次恢复'
            if 自身.清掉已归档的当前():
                return
            if 自身.初始!='waiting':
                return
            工作区=自身.工作区.读列表()
            会话=自身.会话.list.取快照()
            if 工作区.阶段!='ready' or 会话.get('phase')!='ready':
                return
            if 自身.主引用 is not None:
                自身.初始='done'
                return
            自身.初始='connecting'
            try:
                自身.恢复选中(工作区,会话)
                自身.初始='done'
            except Exception as 原因:
                自身.初始='waiting'
                自身.ctx.日志.警告('工作区界面：初次会话恢复失败',原因)
        卸工作区=自身.ctx.监听('workspaces/changed',核对)
        卸会话=自身.会话.list.订(核对)
        核对()
        def 停():
            '退订'
            卸会话()
            卸工作区()
        return 停

    def 恢复选中(自身,工作区:工作区列表,会话:dict):
        '有子地址就打开它。空白且还在原目录则按预设恢复，否则打开最近工作区'
        # 有子地址就先打开它
        子地址=自身.选中.get('subagentAddress')
        if 子地址 is not None:
            自身.替换主(子地址,False)
            return
        # 已存会话还在，且不是可恢复的空白，就直接打开
        已存号=自身.选中.get('sessionId')
        摘要=None
        if 已存号 is not None:
            摘要=会话['byId'].get(已存号)
        所在=None
        if 摘要 is not None:
            for 项 in 工作区.条目:
                if 摘要['id'] in 项.会话标识:
                    所在=项
                    break
        if 摘要 is not None and (not 摘要.get('blank') or 所在 is None):
            自身.替换主(摘要['id'],False)
            return
        # 空白且目录没变则按预设恢复，否则连上最近工作区
        会话号=None
        if (摘要 is not None and 所在 is not None
                and 摘要.get('cwd')==所在.路径
                and 摘要['id'] not in 工作区.归档会话标识):
            会话号=自身.恢复空白(所在.标识,摘要['id'])
        目标=所在.标识 if 所在 is not None else 最近工作区工具.最近工作区(
            工作区.条目,会话['byId'])
        if 目标 is None and len(工作区.条目)==0 and len(会话['ids'])==0:
            准备=自身.初始化默认工作区()
            if 准备 is not None:
                目标=准备
        if 会话号 is None and 目标 is not None:
            会话号=自身.连接工作区(目标)
        if 会话号 is not None:
            自身.替换主(会话号,False)

    def 初始化默认工作区(自身)->str|None:
        '失败只发提示，不抛。默认目录由内核按系统文档目录解析'
        try:
            实体=自身.工作区.初始化默认()
            return None if 实体 is None else 实体.标识
        except Exception:
            自身.通知({'kind':'defaultWorkspaceFailed'})
            return None

    def 清掉已归档的当前(自身)->bool:
        '当前会话被归档就清空主视图'
        当前=None if 自身.主引用 is None else 自身.主引用.sessionId
        if 当前 is None:
            return False
        if 当前 not in 自身.工作区.读列表().归档会话标识:
            return False
        自身.清空主()
        return True

    def 清空主(自身):
        '放开主引用，选中写空，面板回到对话'
        先前=自身.主引用
        自身.主引用=None
        自身.选中={}
        if 先前 is not None:
            先前.release()
        自身.ctx.layout.选择主面板(None)

    def 替换主(自身,目标,要露出对话,打开前=None):
        '保留新引用并写上选中。要露出对话时把主面板收成对话'
        引用=自身.会话.retain(目标,{'source':'mainView'})
        try:
            if 打开前 is not None:
                打开前(引用.sessionId)
            子地址=自身.会话.subagentAddress(引用.sessionId)
            选中={'sessionId':引用.sessionId}
            if 子地址 is not None:
                选中['subagentAddress']=子地址
            自身.选中=选中
        except Exception:
            引用.release()
            raise
        先前=自身.主引用
        自身.主引用=引用
        if 先前 is not None:
            先前.release()
        if 要露出对话 is True:
            自身.ctx.layout.选择主面板(None)

    #跨插件调用面。方法名是别的包按字面量调用的接口，原文不改
    connectWorkspace=连接工作区
    openSession=打开会话
    openWorkspace=打开工作区
    forkSession=分叉会话
    startSession=开始会话
    archiveSession=归档会话
    unarchiveSession=取消归档会话
    pinSession=置顶会话
    unpinSession=取消置顶会话
    pickDirectory=挑选目录
    listDirectory=列出目录
    createDirectory=创建目录
