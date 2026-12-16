import json,re,time
from ....基础设施.通用工具 import 获取内部数据,设置内部数据
from ....工具.分块列表 import 追加分块列表,迭代分块列表,分块列表模式
from ..异常 import 子智能体名称非法,子智能体名称重复

__all__=[
    '子智能体名录版本',
    '根智能体名',
    '是智能体名',
    '名录名字',
    '兄弟名预留',
    '子智能体名录投影定义',
    '建立名录子体',
    '建立外部名录子体',
    '名录条目于状态',
]

子智能体名录版本=3#新写出的目录载荷版本；v0 到 v2 仍能读
根智能体名='lead'#根的固定名，子体不能占用
名字模式=re.compile(r'^[a-z][a-z0-9-]{0,31}\Z')#一段小写名，最长 32，对不上 UUID

def 是智能体名(值):
    '1 到 32 个小写字母、数字或连字符，以字母开头，且不是根名'
    return isinstance(值,str) and 名字模式.fullmatch(值) is not None and 值!=根智能体名

def 名录名字(条目表):
    '已写入目录的名字；旧条目没有 name'
    return {条目['name'] for 条目 in 条目表 if 'name' in 条目}

def _可选标签(数据):
    '有标签则必须是字符串'
    if 'label' not in 数据 or 数据['label'] is None:
        return None
    if not isinstance(数据['label'],str):
        raise ValueError('子智能体名录 label 必须是字符串')
    return 数据['label']

def _校验名录事件(数据):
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
        标签=_可选标签(数据)
        if 标签 is not None:
            规范['label']=标签
        return 规范
    if 模式=='unknown' and 版本==1:
        标签=_可选标签(数据)
        if 标签 is not None:
            规范['label']=标签
        return 规范
    if 模式=='external' and 版本==2:
        标签=_可选标签(数据)
        if 标签 is not None:
            规范['label']=标签
        return 规范
    #v3 还要兄弟间唯一的 name
    if 版本==3 and (模式=='continuable' or 模式=='external'):
        名字=数据['name'] if 'name' in 数据 else None
        if not 是智能体名(名字):
            raise ValueError('子智能体名录 v3 需要合法 name')
        规范['name']=名字
        if 模式=='continuable':
            标签=数据['label'] if 'label' in 数据 else None
            if not isinstance(标签,str):
                raise ValueError('子智能体名录可续运行需要 label')
            规范['label']=标签
        else:
            标签=_可选标签(数据)
            if 标签 is not None:
                规范['label']=标签
        return 规范
    raise ValueError('子智能体名录事件 mode 不受支持')

_头模式=分块列表模式(_校验名录事件)

def 名录条目于状态(状态):
    '按父名录事件顺序返回当前直接子行。状态为 dict'
    头=状态['head'] if 'head' in 状态 else None
    条目表=[]
    for 数据 in 迭代分块列表(头):
        名录行={'id':数据['childId'],'createdAt':数据['childCreatedAt'],'mode':数据['mode']}
        if 'label' in 数据:
            名录行['label']=数据['label']
        if 'name' in 数据:
            名录行['name']=数据['name']
        条目表.append(名录行)
    return 条目表

def _名录初始(_头,继承事件计数):
    '初始未见名录事实'
    return {'inheritedEventCount':继承事件计数}

def _名录应用(状态,事件):
    '忽略非名录或继承前事件。状态与事件为 dict'
    if 'type' not in 事件 or 事件['type']!='subagent/catalog':
        return 状态
    序号=事件['seq'] if 'seq' in 事件 else None
    继承=状态['inheritedEventCount'] if 'inheritedEventCount' in 状态 else 0
    if 序号 is not None and 序号<继承:
        return 状态
    头=状态['head'] if 'head' in 状态 else None
    规范=_校验名录事件(事件['data'] if 'data' in 事件 else None)
    下一=dict(状态)
    下一['head']=追加分块列表(头,规范)
    return 下一

子智能体名录投影定义={
    'key':'subagentCatalog',
    'schema':None,#Python 侧不做 zod 校验
    'init':_名录初始,
    'apply':_名录应用,
    'view':名录条目于状态,
    'stateVersion':6,
    'wire':{'view':名录条目于状态},
}

def 建立名录子体(父会话,子头,描述符,名字):
    '把一条可续运行直接子发现事实追加到其父会话。父会话为会话；子头与描述符为 dict'
    父会话.追加('subagent/catalog',{
        'version':子智能体名录版本,
        'childId':子头['id'],
        'childCreatedAt':子头['createdAt'],
        'mode':'continuable',
        'label':描述符['label'],
        'name':名字,
    })

def 建立外部名录子体(父会话,子标识,标签,名字):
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
    def __init__(自身,名字,释放):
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

    def 预留(自身,父智能体,已提交,请求名=None):
        '省略请求名时取第一个空闲的 agent-N'
        在途=获取内部数据(父智能体,自身._在途键,None)
        if 在途 is None:
            在途=set()
            设置内部数据(父智能体,自身._在途键,在途)
        def 已占用(名字):
            return 名字 in 已提交 or 名字 in 在途
        #在途集合含本父尚未写入的名字，此后才分配
        if 请求名 is None:
            序号=1
            while 已占用(f'agent-{序号}'):
                序号+=1
            名字=f'agent-{序号}'
        else:
            if not 是智能体名(请求名):
                raise 子智能体名称非法(
                    f'智能体名称 {json.dumps(请求名)} 非法；请使用 1 到 32 个小写字母、数字或连字符，'
                    +f'以字母开头，且不能是 "{根智能体名}"',
                )
            if 已占用(请求名):
                raise 子智能体名称重复(
                    f'智能体名称 {json.dumps(请求名)} 已被你创建的另一个子智能体使用；请另选名称',
                )
            名字=请求名
        在途.add(名字)
        def 释放():
            在途.discard(名字)
            if len(在途)==0 and 获取内部数据(父智能体,自身._在途键,None) is 在途:
                设置内部数据(父智能体,自身._在途键,None)
        return 名字占位(名字,释放)
