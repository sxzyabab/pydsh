'子智能体名录投影：父会话上的直接子发现事实与兄弟名预留'
from __future__ import annotations
lazy import json,re,time
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ....工具.分块列表 import 追加分块列表,迭代分块列表,分块列表模式
lazy from ..异常 import 子智能体名称非法,子智能体名称重复
lazy from ....会话.会话投影 import 投影定义
lazy from ..类型.投影类型 import 名录条目
if 仅类型检查:
    from ....内核.会话 import 会话,会话事件
    from .描述符 import 可续运行子智能体描述符数据

__all__=[
    '子智能体名录版本',
    '根智能体名',
    '智能体名工具',
    '名录名字',
    '兄弟名预留',
    '子智能体名录投影定义',
    '建立名录子体',
    '建立外部名录子体',
    '名录状态工具',
    '名录线视图',
]

子智能体名录版本=3#新写出的目录载荷版本；v0 到 v2 仍能读
根智能体名='lead'#根的固定名，子体不能占用
名字模式=re.compile(r'^[a-z][a-z0-9-]{0,31}\Z')#一段小写名，最长 32，对不上 UUID

class 智能体名工具:
    '判断一段文本是不是合法的子智能体名'

    @staticmethod
    def 是智能体名(值:object)->bool:
        '1 到 32 个小写字母、数字或连字符，以字母开头，且不是根名'
        return isinstance(值,str) and 名字模式.fullmatch(值) is not None and 值!=根智能体名

def 名录名字(条目表:tuple)->set:
    '已写入目录的名字；旧条目没有名字'
    名字集=set()
    for 条目 in 条目表:
        if 条目.名字 is not None:
            名字集.add(条目.名字)
    return 名字集

class 名录事件工具:
    '目录事件载荷的校验。载荷是落盘记录，保持字典'
    @staticmethod
    def 可选标签(数据:dict)->str|None:
        '有标签则必须是字符串'
        if 'label' not in 数据 or 数据['label'] is None:
            return None
        if not isinstance(数据['label'],str):
            raise ValueError('子智能体名录 label 必须是字符串')
        return 数据['label']

    @staticmethod
    def 校验(数据:dict)->dict:
        'v0/v1 记本地模式，v1 另收 unknown，v2 记外部执行，v3 给可续运行和外部执行加上兄弟间唯一的 name'
        if not isinstance(数据,dict):
            raise ValueError('子智能体名录事件必须是对象')
        版本=数据['version'] if 'version' in 数据 else None
        if 版本 not in (0,1,2,3):
            raise ValueError('子智能体名录事件版本不匹配')
        if 'childId' not in 数据 or not isinstance(数据['childId'],str):
            raise ValueError('子智能体名录事件需要 childId')
        创建于=数据['childCreatedAt'] if 'childCreatedAt' in 数据 else None
        if not isinstance(创建于,int) or isinstance(创建于,bool) or 创建于<0:
            raise ValueError('子智能体名录事件需要 childCreatedAt')
        模式=数据['mode'] if 'mode' in 数据 else None
        #版本、子 id 与创建时刻先收成公共行
        规范={'version':版本,'childId':数据['childId'],'childCreatedAt':创建于,'mode':模式}
        #v0 到 v2 在对应模式下直接返回
        if 模式=='continuable' and 版本 in (0,1):
            标签=数据['label'] if 'label' in 数据 else None
            if not isinstance(标签,str):
                raise ValueError('子智能体名录可续运行需要 label')
            规范['label']=标签
            return 规范
        if 模式=='one-shot' and 版本 in (0,1):
            标签=名录事件工具.可选标签(数据)
            if 标签 is not None:
                规范['label']=标签
            return 规范
        if 模式=='unknown' and 版本==1:
            标签=名录事件工具.可选标签(数据)
            if 标签 is not None:
                规范['label']=标签
            return 规范
        if 模式=='external' and 版本==2:
            标签=名录事件工具.可选标签(数据)
            if 标签 is not None:
                规范['label']=标签
            return 规范
        #v3 还要兄弟间唯一的 name
        if 版本==3 and (模式=='continuable' or 模式=='external'):
            名字=数据['name'] if 'name' in 数据 else None
            if not 智能体名工具.是智能体名(名字):
                raise ValueError('子智能体名录 v3 需要合法 name')
            规范['name']=名字
            if 模式=='continuable':
                标签=数据['label'] if 'label' in 数据 else None
                if not isinstance(标签,str):
                    raise ValueError('子智能体名录可续运行需要 label')
                规范['label']=标签
            else:
                标签=名录事件工具.可选标签(数据)
                if 标签 is not None:
                    规范['label']=标签
            return 规范
        raise ValueError('子智能体名录事件 mode 不受支持')

_头模式=分块列表模式(名录事件工具.校验)

class 名录状态工具:
    '从落盘折叠字典取出当前直接子'

    @staticmethod
    def 名录条目于状态(状态:dict)->tuple:
        '按父名录事件顺序返回当前直接子。状态是落盘折叠字典'
        头=状态['head'] if 'head' in 状态 else None
        条目表=[]
        for 数据 in 迭代分块列表(头):
            标签=数据['label'] if 'label' in 数据 else None
            名字=数据['name'] if 'name' in 数据 else None
            条目表.append(名录条目(数据['childId'],数据['childCreatedAt'],数据['mode'],标签,名字))
        return tuple(条目表)

def 名录线视图(状态:dict)->list:
    '把折叠状态收成客户端可见的名录行。线协议字典只在这里出现'
    return [条目.转字典() for 条目 in 名录状态工具.名录条目于状态(状态)]

class 名录投影工具:
    '目录投影单元的折叠函数'
    @staticmethod
    def 初始(_头:object,继承事件计数:int)->dict:
        '初始未见名录事实'
        return {'inheritedEventCount':继承事件计数}

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        '忽略非名录或继承前事件。状态为 dict，事件为会话事件对象'
        if 事件.类型!='subagent/catalog':
            return 状态
        序号=事件.序号
        继承=状态['inheritedEventCount'] if 'inheritedEventCount' in 状态 else 0
        if 序号<继承:
            return 状态
        头=状态['head'] if 'head' in 状态 else None
        规范=名录事件工具.校验(事件.数据)
        下一=dict(状态)
        下一['head']=追加分块列表(头,规范)
        return 下一

子智能体名录投影定义=投影定义(
    'subagentCatalog',6,None,名录投影工具.初始,名录投影工具.应用,名录线视图,
)

def 建立名录子体(父会话:会话,子头:dict,描述符:可续运行子智能体描述符数据,名字:str):
    '把一条可续运行直接子发现事实追加到其父会话。子头为会话头字典，描述符为可续运行描述符'
    父会话.追加('subagent/catalog',{
        'version':子智能体名录版本,
        'childId':子头['id'],
        'childCreatedAt':子头['createdAt'],
        'mode':'continuable',
        'label':描述符.标签,
        'name':名字,
    })

def 建立外部名录子体(父会话:会话,子标识:str,标签:str|None,名字:str):
    '记录一次没有本地子会话的外部执行'
    父会话.追加('subagent/catalog',{
        'version':子智能体名录版本,
        'childId':子标识,
        'childCreatedAt':int(time.time()*1000),
        'mode':'external',
        'label':标签,
        'name':名字,
    })

class 名字占位:
    '一次启动占住的兄弟名，重复释放无害'
    def __init__(自身,名字:str,释放:可调用):
        自身.名字=名字
        自身._释放=释放
        自身._已释放=False

    def 释放(自身):
        '把名字还给在途池'
        if 自身._已释放:
            return
        自身._已释放=True
        自身._释放()

class 兄弟名预留:
    '按精确活父占住尚未写入目录的兄弟名'
    def __init__(自身):
        自身._在途键='子智能体名录.在途'#父内部数据上的名字集合键，集合里只有字符串

    def 预留(自身,父智能体:object,已提交:set,请求名:str|None=None)->名字占位:
        '省略请求名时取第一个空闲的 agent-N'
        在途=获取内部数据(父智能体,自身._在途键,None)
        if 在途 is None:
            在途=set()
            设置内部数据(父智能体,自身._在途键,在途)
        #在途集合含本父尚未写入的名字，此后才分配
        if 请求名 is None:
            名字=自身.取空闲序号名(已提交,在途)
        else:
            if not 智能体名工具.是智能体名(请求名):
                raise 子智能体名称非法(
                    f'智能体名称 {json.dumps(请求名)} 非法；请使用 1 到 32 个小写字母、数字或连字符，'
                    +f'以字母开头，且不能是 "{根智能体名}"',
                )
            if 请求名 in 已提交 or 请求名 in 在途:
                raise 子智能体名称重复(
                    f'智能体名称 {json.dumps(请求名)} 已被你创建的另一个子智能体使用；请另选名称',
                )
            名字=请求名
        在途.add(名字)
        return 名字占位(名字,自身.造释放(父智能体,在途,名字,自身._在途键))

    @staticmethod
    def 取空闲序号名(已提交:set,在途:set)->str:
        '第一个既未提交也不在途的 agent-N'
        序号=1
        while f'agent-{序号}' in 已提交 or f'agent-{序号}' in 在途:
            序号+=1
        return f'agent-{序号}'

    @staticmethod
    def 造释放(父智能体:object,在途:set,名字:str,在途键:str)->可调用:
        '释放闭包：名字离池，池空则把内部数据槽清掉'
        def 释放():
            '归还名字'
            在途.discard(名字)
            if len(在途)==0 and 获取内部数据(父智能体,在途键,None) is 在途:
                设置内部数据(父智能体,在途键,None)
        return 释放
