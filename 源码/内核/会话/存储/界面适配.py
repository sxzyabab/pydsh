'会话存储的界面一侧：绑定、占用、检索、作用域、列表快照。binding/create/using/search/refresh/refreshProjections/sessionOf/fork/retain/retainInfo/scope/scopeOf/subagentAddress 对应上游 SessionStore 的服务方法名，是外部协议层，不可改。上游跨进程的接口形状留在这一层，不进内核'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from uuid import uuid4
lazy from ...作用域 import 作用域,上下文作用域标签
lazy from ..事件.界面会话 import 会话绑定,会话列表源,持有,保留源,来源占用
lazy from ..异常 import 会话错误
lazy from ....工具.工作区路径 import 工作区路径工具#显示标题的目录名回退
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..事件.界面会话 import 界面会话

__all__=['会话存储界面']

@数据类(frozen=True)
class 会话摘要:
    '列表里一份会话。空值也写回原键，界面按这些键读'
    标识:object
    会话标识:object
    标题:object
    显示标题:object
    工作目录:object
    正在运行:bool
    空白:bool
    更新于:object
    父标识:object
    来源:object
    按来源保留:tuple

    def 转字典(自身)->dict:
        '交给界面前按原键组回'
        return {
            'id':自身.标识,
            'sessionId':自身.会话标识,
            'title':自身.标题,
            'displayTitle':自身.显示标题,
            'cwd':自身.工作目录,
            'running':自身.正在运行,
            'blank':自身.空白,
            'updatedAt':自身.更新于,
            'parentId':自身.父标识,
            'origin':自身.来源,
            'retainedBy':{项.来源:项.次数 for 项 in 自身.按来源保留},
        }

@数据类(frozen=True)
class 列表快照:
    '界面订阅的会话列表。phase 恒为 ready，投影表恒为空'
    摘要列表:tuple

    def 转字典(自身)->dict:
        '交给界面前按原键组回。ids 保持摘要顺序'
        return {
            'ids':[摘要.标识 for 摘要 in 自身.摘要列表],
            'byId':{摘要.标识:摘要.转字典() for 摘要 in 自身.摘要列表},
            'phase':'ready',
            'projectionsBySession':{},
        }

@数据类(frozen=True)
class 创建元数据:
    '创建会话时从界面选项收来的头字段。缺席的不写'
    工作目录:object=None
    预设:object=None

    def 转字典(自身)->dict:
        '放进创建选项前按原键组回'
        结果={}
        if 自身.工作目录 is not None:
            结果['cwd']=自身.工作目录
        if 自身.预设 is not None:
            结果['agentPreset']=自身.预设
        return 结果

@数据类(frozen=True)
class 创建选项:
    '有元数据时交给创建的那一份选项'
    元数据:创建元数据

    def 转字典(自身)->dict:
        '创建会话前按原键组回'
        return {'meta':自身.元数据.转字典()}

@数据类(frozen=True)
class 检索过滤:
    '检索请求里的一条事件过滤'
    种类:str
    过滤值:tuple

    def 转字典(自身)->dict:
        '交给检索服务前按原键组回'
        return {'kind':自身.种类,'values':list(自身.过滤值)}

@数据类(frozen=True)
class 检索请求:
    '交给 sessionQuery 的检索'
    查询:str
    过滤:tuple
    上限:int

    def 转字典(自身)->dict:
        '交给检索服务前按原键组回'
        return {
            'query':自身.查询,
            'eventFilters':[项.转字典() for 项 in 自身.过滤],
            'limit':自身.上限,
        }

@数据类(frozen=True)
class 检索条目:
    '一条检索命中'
    会话标识:object
    摘要:object

    def 转字典(自身)->dict:
        '交给界面前按原键组回'
        return {'sessionId':自身.会话标识,'snippet':自身.摘要}

@数据类(frozen=True)
class 检索值:
    '检索成功包里的条目与是否还有更多'
    条目:tuple
    还有更多:bool

    def 转字典(自身)->dict:
        '交给界面前按原键组回'
        return {
            'items':[项.转字典() for 项 in 自身.条目],
            'hasMore':自身.还有更多,
        }

@数据类(frozen=True)
class 检索结果:
    '检索接口的成功包。ok 恒为真'
    检索内容:检索值

    def 转字典(自身)->dict:
        '交给界面前按原键组回'
        return {'ok':True,'value':自身.检索内容.转字典()}

@数据类(frozen=True)
class 子地址:
    '有父会话时交给界面的子地址'
    父会话标识:str
    子会话标识:str
    形态:object

    def 转字典(自身)->dict:
        '交给界面前按原键组回'
        return {
            'parentSessionId':自身.父会话标识,
            'childSessionId':自身.子会话标识,
            'mode':自身.形态,
        }

默认搜索结果上限=20
搜索短语最大码点=500
搜索摘要最大码点=240
搜索消息类型=('user/message','assistant/message')

class 界面适配工具:
    '会话存储界面一侧的纯查询'

    @staticmethod
    def 默认显示标题(会话头:dict,标识:str)->str:
        '没有持久标题时用工作目录末段，再退到会话标识。与上游 displayTitle 的回退一致'
        目录=会话头.get('cwd')
        if isinstance(目录,str) and 目录!='':
            基=工作区路径工具.工作区标题自(目录)
            if 基!='':
                return 基
            return 目录
        return 标识

class 会话存储界面:
    '会话存储的界面适配。上游 ISessions 的形状只出现在这里'

    def _初始化界面(自身):
        '建界面侧表与列表源。由门面构造时调用一次'
        自身.list=会话列表源(自身)
        自身.searchResultLimit=默认搜索结果上限
        自身._绑定表={}
        自身._按来源保留={}
        自身._保留源表={}

    def _列表快照(自身)->dict:
        '把在线会话收成界面要的 ids 与 byId'
        摘要列表=[]
        for 会话对象 in 自身.列出():
            会话头=会话对象.header if isinstance(会话对象.header,dict) else {}
            #列表标题权威是日志最后一条 session/title，与折叠会话标题同一规则
            持久标题=next((事件.数据['title'] for 事件 in reversed(会话对象.events)
                if 事件.类型=='session/title'),None)
            有标题=isinstance(持久标题,str) and 持久标题!=''
            显示标题=持久标题 if 有标题 else 界面适配工具.默认显示标题(会话头,会话对象.id)
            占用表=自身._按来源保留.get(会话对象.id) or {}
            摘要列表.append(会话摘要(
                会话对象.id,会话对象.id,持久标题,显示标题,
                会话头.get('cwd'),
                False,#运行态不在这份内存头里
                len(会话对象.events)==0,
                会话头['createdAt'] if 'createdAt' in 会话头 else 0,
                会话头.get('parentSession'),会话头.get('origin'),
                tuple(来源占用(来源,次数) for 来源,次数 in 占用表.items()),
            ))
        return 列表快照(tuple(摘要列表)).转字典()

    def binding(自身,标识:str)->会话绑定|None:
        '同一标识始终返回同一个绑定。不在线则 None'
        会话对象=自身.获取(标识)
        if 会话对象 is None:
            旧绑定=自身._绑定表.pop(标识,None)
            if 旧绑定 is not None:
                旧绑定.拆除()
            return None
        既有绑定=自身._绑定表.get(标识)
        if 既有绑定 is None:
            既有绑定=会话绑定(会话对象,作用域.创建(自身.ctx,标识),自身)
            自身._绑定表[标识]=既有绑定
        return 既有绑定

    def create(自身,选项:dict|None=None)->str:
        '创建或复用空白会话，返回会话标识'
        选项={} if 选项 is None else 选项
        #上游拒绝同时给两个位置
        if 选项.get('workspaceId') is not None and 选项.get('cwd') is not None:
            raise 会话错误('创建会话时 workspaceId 与 cwd 只能给一个')
        注册表=None
        工作区=None
        if 选项.get('workspaceId') is not None:
            注册表=自身.ctx.get('workspaceRegistry')
            if 注册表 is None:
                raise 会话错误('创建会话需要 workspaceRegistry 服务')
            工作区=注册表[选项['workspaceId']]
            if 工作区 is None:
                raise 会话错误(f'工作区 {选项["workspaceId"]!r} 不存在')
        目录=工作区.路径 if 工作区 is not None else 选项.get('cwd')
        点名=选项.get('sessionId')
        if 点名 is not None:
            点名=自身._可复用标识(点名,注册表,工作区)
        if 点名 is None:
            #上游此处由会话控制器铸造 session-<随机>。存储计数器铸的 session-<n> 会与盘上旧日志撞名
            点名='session-'+uuid4().hex
        元数据=创建元数据(目录,选项.get('agentPreset'))
        if 目录 is None and 元数据.预设 is None:
            创建参数=None
        else:
            创建参数=创建选项(元数据).转字典()
        会话对象=自身.创建(点名,创建参数)
        if 工作区 is not None:
            工作区.挂接会话(会话对象.id)
        return 会话对象.id

    def _可复用标识(自身,点名:str,注册表:object,工作区:object)->str|None:
        '点名的空白会话若仍可复用就交回它的标识，否则交回 None 表示另造'
        已有=自身.获取(点名)
        if 已有 is None or len(已有.events)>0:
            return None
        if 注册表 is None:
            注册表=自身.ctx.get('workspaceRegistry')
        if 注册表 is not None and 点名 in 注册表.归档会话标识列:
            return None
        if 工作区 is not None and 点名 not in 工作区.会话标识列:
            return None
        return 点名

    def using(自身,目标:object,选项:dict|None,操作:可调用)->object:
        '持有一份引用直到回调结束。获取失败和回调失败都原样抛出'
        引用=自身.retain(目标,选项)
        try:
            return 操作(引用)
        finally:
            引用.release()

    def search(自身,查询:str,信号:object=None)->dict:
        '检索会话消息。数据来自 sessionQuery，不另造索引'
        #本仓库没有取消令牌。信号参数留给调用方，读取本身不中断
        if not isinstance(查询,str) or 查询.strip()=='':
            raise 会话错误('检索短语不能为空')
        文本=查询.strip()
        if len(文本)>搜索短语最大码点:
            raise 会话错误(f'检索短语至多 {搜索短语最大码点} 个码点')
        if '\0' in 文本:
            raise 会话错误('检索短语不得含 NUL')
        引擎=自身.ctx.get('sessionQuery')
        if 引擎 is None:
            raise 会话错误('本部署没有挂载 sessionQuery，无法检索会话')
        页=引擎.搜索会话(检索请求(
            文本,(
                检索过滤('type',搜索消息类型),
                检索过滤('surface',('current',)),
            ),
            自身.searchResultLimit,
        ).转字典())
        条目=tuple(
            检索条目(
                命中.最佳命中.会话号,
                命中.最佳命中.摘要[:搜索摘要最大码点],
            )
            for 命中 in 页.条目
        )
        #界面按 ISessions 拆 ok/value。value 才是 items 与 hasMore
        return 检索结果(检索值(条目,页.有下一游标)).转字典()

    def refresh(自身):
        '重新发布列表快照'
        自身.list.通知()

    def refreshProjections(自身,标识:str|None=None):
        '投影在内核会话上，没有另一份要刷新。恒返回 None，只为满足界面调用'
        return None

    def sessionOf(自身,上下文对象:上下文)->界面会话|None:
        '从会话作用域上下文读回界面会话。没有标签或不在线则 None'
        标识=自身.scopeOf(上下文对象)
        if 标识 is None:
            return None
        绑定=自身.binding(标识)
        return None if 绑定 is None else 绑定.session

    def fork(自身,选项:object)->str:
        '按界面给出的会话标识和序号分叉，返回子会话标识'
        选项=选项 if isinstance(选项,dict) else {}
        return 自身.分叉(选项.get('sessionId'),选项.get('atSeq')).id

    def _记下保留(自身,标识:str,来源:object):
        '按来源加一次占用，并让列表和 retainInfo 重算'
        if 来源 is None:
            return
        表=自身._按来源保留.setdefault(标识,{})
        表[来源]=表.get(来源,0)+1
        自身.list.通知()
        源=自身._保留源表.get(标识)
        if 源 is not None:
            源.通知()

    def _放开保留(自身,标识:str,来源:object):
        '按来源减一次占用'
        表=自身._按来源保留.get(标识)
        if 表 is None or 来源 not in 表:
            return
        表[来源]-=1
        if 表[来源]<=0:
            del 表[来源]
        if not 表:
            del 自身._按来源保留[标识]
        自身.list.通知()
        源=自身._保留源表.get(标识)
        if 源 is not None:
            源.通知()

    def retain(自身,目标:object,选项:dict|None=None)->持有:
        '按 source 记下占用。界面用 mainView 判断当前主会话'
        标识=目标
        if isinstance(目标,dict):
            #两个键择一，缺失才回落。空串是合法标识形态，不能当缺失
            子标识=目标.get('childSessionId')
            标识=子标识 if 子标识 is not None else 目标.get('sessionId')
        会话对象=自身.获取(标识)
        if 会话对象 is None:
            raise 会话错误(f'会话 {标识!r} 未找到')
        来源=选项.get('source') if isinstance(选项,dict) else None
        自身._记下保留(标识,来源)
        return 持有(标识,会话对象,自身.binding(标识),自身,来源)

    def retainInfo(自身,标识:str)->保留源:
        '界面要的可观察保留信息'
        源=自身._保留源表.get(标识)
        if 源 is None:
            源=保留源(自身,标识)
            自身._保留源表[标识]=源
        return 源

    def scope(自身,标识:str)->上下文|None:
        '这个会话的作用域上下文，与绑定上的 ctx 是同一个对象'
        if 自身.获取(标识) is None:
            return None
        return 自身.binding(标识).ctx

    def scopeOf(自身,拥有方:object)->str|None:
        '从作用域对象读回会话标识。读不到就是 None'
        if isinstance(拥有方,dict) and 'sessionId' in 拥有方:
            return 拥有方.get('sessionId')
        return 上下文作用域标签.读取(拥有方)

    def subagentAddress(自身,标识:str)->dict|None:
        '有父会话时给出子地址，否则 None'
        会话对象=自身.获取(标识)
        if 会话对象 is None:
            return None
        会话头=会话对象.header if isinstance(会话对象.header,dict) else {}
        父会话标识=会话头.get('parentSession')
        if not isinstance(父会话标识,str) or 父会话标识=='':
            return None
        return 子地址(
            父会话标识,标识,会话头['origin'] if 'origin' in 会话头 else 'child',
        ).转字典()
