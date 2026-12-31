'界面适配：把内核会话日志暴露成上游界面要的可观察源。这一层的类只读内核，不拥有任何权威数据。readAttachment/loadOlder/loadThrough/rename/release 对应上游 client 的界面会话接口，是外部协议层，不可改'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 会话错误
lazy from .事件源 import 会话事件监听,事件源,投影集合
if 仅类型检查:
    from ...作用域 import 作用域
    from ..日志.会话 import 会话
    from ..存储.存储服务 import 会话存储
    from .信封 import 会话事件

__all__=[
    '界面会话查询工具','会话快照','界面会话','会话绑定','会话列表源','持有','保留源',
    '来源占用','子智能体壳','改名值','改名结果','保留快照',
]

class 界面会话查询工具:
    '界面侧对内核事件树的只读查询'

    @staticmethod
    def 寻找图像引用(节点:object,目标标识:str)->dict|None:
        '在事件树里找 attachmentId 对上的图像引用'
        if isinstance(节点,dict):
            附件=节点.get('attachment')#图像块上的线上引用
            if 节点.get('type')=='image' and isinstance(附件,dict) and str(附件.get('attachmentId'))==目标标识:
                return 附件
            for 值 in 节点.values():
                命中=界面会话查询工具.寻找图像引用(值,目标标识)
                if 命中 is not None:
                    return 命中
        elif isinstance(节点,list):
            for 项 in 节点:
                命中=界面会话查询工具.寻找图像引用(项,目标标识)
                if 命中 is not None:
                    return 命中
        return None

@数据类(frozen=True)
class 来源占用:
    '一份会话在某个来源下的占用次数'
    来源:str
    次数:int


@数据类(frozen=True)
class 子智能体壳:
    '界面快照上的子智能体。界面按 address 读里面的地址字典'
    地址:dict

    def 转字典(自身)->dict:
        '放进界面快照前按原键组回'
        return {'address':自身.地址}


@数据类(frozen=True)
class 改名值:
    '改名成功包里的标题与序号'
    标题:object
    序号:object

    def 转字典(自身)->dict:
        '交给界面前按原键组回'
        return {'title':自身.标题,'seq':自身.序号}

@数据类(frozen=True)
class 改名结果:
    '改名接口的成功包。ok 恒为真'
    改名内容:改名值

    def 转字典(自身)->dict:
        '交给界面前按原键组回'
        return {'ok':True,'value':自身.改名内容.转字典()}

@数据类(frozen=True)
class 保留快照:
    '按来源给出的占用。界面按 referenceCount、retainedBy 读取'
    引用数:int
    按来源:tuple

    def 转字典(自身)->dict:
        '交给界面前按原键组回'
        return {'referenceCount':自身.引用数,'retainedBy':{项.来源:项.次数 for 项 in 自身.按来源}}

@数据类(frozen=True)
class 会话快照:
    '''一份会话的界面快照。

    界面按点号读这些中文名字。这是对象，不是字典。
    子智能体是子地址的线上形态，界面按 address 键读，因此保持字典
    '''
    会话标识:str
    正在运行:bool
    还是空白:bool
    已经提交过:bool
    正在等第一轮:bool
    已经移除:bool=False
    子智能体:dict|None=None
    待提交:tuple=()
    打开状态:str='open'
    打开错误:object=None
    还有更早:bool=False
    历史曾经不完整:bool=False
    正在加载更早:bool=False
    历史加载状态:str='idle'
    提交错误:object=None
    最近智能体错误:str|None=None


class 界面会话:
    '界面读到的会话。历史已在内核日志里，不再向另一进程翻页'

    def __init__(自身,会话对象:会话,存储:会话存储):
        '记下内核会话。界面按上游读 sessionId，日志身份仍是 id'
        自身._会话=会话对象
        自身._存储=存储
        自身.id=会话对象.id
        自身.sessionId=会话对象.id
        自身.projections=投影集合(会话对象,存储)
        自身._监听器=会话事件监听(存储,会话对象.id,自身._收到事件)
        自身._快照=None

    def _收到事件(自身,事件:会话事件):
        '这份会话有新事件就作废快照并广播'
        自身._快照=None
        自身._存储.ctx.广播('session/view-invalidated',自身.sessionId)

    def 读快照(自身)->会话快照:
        '这一份界面快照。值只来自内核日志和本存储'
        if 自身._快照 is not None:
            return 自身._快照
        事件列表=自身._会话.events
        打开轮次=None#还没被 turn/end 关上的轮次
        有用户消息=False
        有轮次开始=False
        for 事件 in 事件列表:#后写覆盖，最后一条没关上的 turn/start 才算运行
            if 事件.类型=='user/message':
                有用户消息=True
            elif 事件.类型=='turn/start':
                有轮次开始=True
                打开轮次=事件.数据['turn']
            elif 事件.类型=='turn/end':
                打开轮次=None
        地址=自身._存储.subagentAddress(自身.sessionId)
        自身._快照=会话快照(
            会话标识=自身.sessionId,
            正在运行=打开轮次 is not None,
            还是空白=len(事件列表)==0,
            已经提交过=有用户消息,
            正在等第一轮=有用户消息 and not 有轮次开始,
            子智能体=None if 地址 is None else 子智能体壳(地址).转字典(),
        )
        return 自身._快照

    def 订(自身,回调:可调用)->可调用:
        '日志有新事件时通知。听的是本存储的 session/event'
        自身._监听器.开始()
        def 变化(标识:str):
            '别份会话的作废直接丢掉'
            if 标识!=自身.sessionId:
                return
            回调()
        return 自身._存储.ctx.监听('session/view-invalidated',变化)

    def readAttachment(自身,键:object)->object:
        '按日志里的图像引用调用 attachments.读取图像，原样返回已存储图像'
        目标=str(键)#调用方给的是 attachmentId
        引用=None
        for 事件 in 自身._会话.events:
            引用=界面会话查询工具.寻找图像引用(事件,目标)
            if 引用 is not None:
                break
        if 引用 is None:
            raise 会话错误('这张图没有被本会话的任何事件引用')
        附件服务=自身._存储.ctx.get('attachments')
        if 附件服务 is None:
            raise 会话错误('readAttachment 缺少 attachments 服务')
        return 附件服务.读取图像(引用)

    def loadOlder(自身):
        '内核日志一次给全，没有更早的一页'
        return None

    def loadThrough(自身,序号:int)->list:
        '返回序号以内的事件'
        return [事件 for 事件 in 自身._会话.events if 事件.序号<=序号]

    def rename(自身,标题:str)->dict:
        '用户改名交给 sessionTitle。成功包的 seq 取服务快照里的 eventSeq'
        标题服务=自身._存储.ctx.获取服务('sessionTitle')
        if 标题服务 is None:
            raise 会话错误('改名前需要本部署挂载会话标题服务')
        接受=标题服务.重命名(自身._会话,标题)
        自身._存储.list.通知()
        return 改名结果(改名值(接受['title'],接受['eventSeq'])).转字典()

    def 拆除(自身):
        '摘掉快照用的 session/event 监听'
        自身._监听器.拆除()


class 会话绑定:
    '界面按标识拿到的稳定绑定'

    def __init__(自身,会话对象:会话,句柄:作用域,存储:会话存储):
        '作用域上下文来自本存储为这份会话铸造的作用域'
        自身.sessionId=会话对象.id
        自身.session=界面会话(会话对象,存储)
        自身.eventSource=事件源(会话对象,存储)
        自身.ctx=句柄.上下文
        自身._句柄=句柄#拆除时拆掉作用域纤程
        自身._已拆=False

    def 拆除(自身):
        '拆掉事件窗、投影监听和作用域纤程'
        if 自身._已拆:
            return
        自身._已拆=True
        自身.eventSource.拆除()
        自身.session.拆除()
        自身.session.projections.拆除()
        自身._句柄.拆除()


class 会话列表源:
    '界面订阅的会话列表。数据来自本存储'

    def __init__(自身,存储:会话存储):
        '记下存储'
        自身._存储=存储
        自身._缓存=None

    def 取快照(自身)->dict:
        '当前列表。通知之前反复调用返回同一份'
        if 自身._缓存 is None:
            自身._缓存=自身._存储._列表快照()
        return 自身._缓存

    def 订(自身,回调:可调用)->可调用:
        '会话列表变了就叫一次'
        return 自身._存储.ctx.监听('session/list-changed',回调)

    def 通知(自身):
        '存储变了就作废缓存再广播'
        自身._缓存=None
        自身._存储.ctx.广播('session/list-changed')


class 持有:
    '界面持有一次会话引用。binding 就是存储 binding() 交回的那一个对象'

    def __init__(自身,标识:str,会话对象:会话,绑定:会话绑定,存储:会话存储,来源:str|None):
        '记下占用来源，放开时从列表快照里减掉'
        自身.sessionId=标识
        自身.session=会话对象
        自身.ready=True
        自身.binding=绑定#与 binding() 同一个对象
        自身._存储=存储#保留计数的主人
        自身._来源=来源#mainView 等来源名
        自身._已放=False

    def release(自身):
        '减掉这一次占用并通知界面'
        if 自身._已放:
            return None
        自身._已放=True
        if 自身._来源 is not None:
            自身._存储._放开保留(自身.sessionId,自身._来源)
        return None


class 保留源:
    'retainInfo 要的可观察源'

    def __init__(自身,存储:会话存储,标识:str):
        '记下存储与标识'
        自身._存储=存储
        自身._标识=标识

    def 读快照(自身)->dict:
        '按来源给出占用次数。界面用 mainView 判断当前主会话'
        表=自身._存储._按来源保留.get(自身._标识) or {}
        return 保留快照(sum(表.values()),tuple(来源占用(来源,次数) for 来源,次数 in 表.items())).转字典()

    def 通知(自身):
        '这一份会话的占用变了就广播'
        自身._存储.ctx.广播('session/retain-changed',自身._标识)

    def 订(自身,回调:可调用)->可调用:
        '这份会话的占用变了就叫一次'
        def 变化(标识:str):
            '别份会话的占用变化直接丢掉'
            if 标识!=自身._标识:
                return
            回调()
        return 自身._存储.ctx.监听('session/retain-changed',变化)
