from typing import Literal,NotRequired,TypedDict
from ....会话检索.会话查询 import 会话状态不可信
from ..异常 import 子智能体错误,子智能体查询不可用,子智能体投影不可用,子智能体会话存储不可用

def _名录值(观察):
    '从一次会话观察取出 subagentCatalog'
    投影=观察.projections
    if not isinstance(投影,dict):
        return None
    值=投影['values'] if 'values' in 投影 else 投影#活观察把投影包在 values 里
    if not isinstance(值,dict) or 'subagentCatalog' not in 值:
        return None
    return 值['subagentCatalog']

def 列举子体(上下文,父会话标识,信号=None):
    '经活优先会话观察读取父的耐久直接子目录'
    查询=上下文.获取服务('sessionQuery')
    if 查询 is None:
        raise 子智能体查询不可用(
            '列举子智能体需要 sessionQuery 服务（请加载 @deepseek-ai/dsh-session-query）',
        )
    选项={}#列举不再把调用方信号放进观察
    观察=查询.observeSession(父会话标识,选项)
    try:
        条目=_名录值(观察)
        if 条目 is None:
            raise 子智能体投影不可用(
                '列举子智能体需要已注册的 subagentCatalog 投影',
            )
        return list(条目)
    finally:
        观察.close()

def 列举后代(上下文,根会话标识,信号=None):
    '按父目录稳定前序走可达目录。外部是叶子；unknown 仍往下走并记 unsupported'
    会话表=上下文.获取服务('sessions')
    if 会话表 is None:
        raise 子智能体会话存储不可用(
            '列举子智能体需要会话存储（请加载 @deepseek-ai/dsh-session）',
        )
    def 读子(标识):
        '读一个父的直接子'
        return 列举子体(上下文,标识,信号)
    #根的直接子按目录反序压栈，弹出后就是前序
    栈=[{'entry':条目,'parentId':根会话标识,'depth':1} for 条目 in reversed(读子(根会话标识))]
    访问过的标识=set([根会话标识])
    结果=[]
    while len(栈)>0:
        位置=栈.pop()
        条目=位置['entry']
        if 条目['id'] in 访问过的标识:
            continue
        访问过的标识.add(条目['id'])
        try:
            孩子们=[] if 条目['mode']=='external' else 读子(条目['id'])
        except 子智能体错误:
            raise
        except BaseException as 错误:
            原因='corrupt' if isinstance(错误,会话状态不可信) else 'unavailable'
            结果.append({'kind':'diagnostic','id':条目['id'],'parentId':位置['parentId'],'depth':位置['depth'],'reason':原因})
            continue
        #读子失败已停支；unknown 只记诊断，孩子仍压回栈
        if 条目['mode']=='unknown':
            结果.append({'kind':'diagnostic','id':条目['id'],'parentId':位置['parentId'],'depth':位置['depth'],'reason':'unsupported'})
        else:
            子行={字段名:字段值 for 字段名,字段值 in 条目.items() if 字段名!='createdAt'}
            取=会话表.获取
            子行['kind']='child'
            子行['parentId']=位置['parentId']
            子行['depth']=位置['depth']
            子行['activity']='inactive' if 取(条目['id']) is None else 'running'
            子行['hasChildren']=len(孩子们)>0
            结果.append(子行)
        for 孩子 in reversed(list(孩子们)):
            栈.append({'entry':孩子,'parentId':条目['id'],'depth':位置['depth']+1})
    return 结果

class 子智能体列举一次性子体(TypedDict):
    kind:Literal['child']
    id:str
    activity:Literal['running','inactive']
    hasChildren:bool
    mode:Literal['one-shot']
    label:NotRequired[str]

class 子智能体列举外部子体(TypedDict):
    '没有本地子会话的外部执行'
    kind:Literal['child']
    id:str
    activity:Literal['running','inactive']
    hasChildren:bool#外部执行是叶子
    mode:Literal['external']
    label:NotRequired[str]

class 子智能体列举可续运行子体(TypedDict):
    kind:Literal['child']
    id:str
    activity:Literal['running','inactive']
    hasChildren:bool
    mode:Literal['continuable']
    label:str

class 子智能体列举诊断(TypedDict):
    kind:Literal['diagnostic']
    id:str
    reason:Literal['corrupt','unsupported','unavailable']

子智能体列举条目=子智能体列举一次性子体|子智能体列举外部子体|子智能体列举可续运行子体|子智能体列举诊断

class 子智能体后代列举外部(子智能体列举外部子体):
    parentId:str
    depth:int#相对所请求根的边距

class 子智能体后代列举一次性(子智能体列举一次性子体):
    parentId:str
    depth:int#相对所请求根的边距

class 子智能体后代列举可续运行(子智能体列举可续运行子体):
    parentId:str
    depth:int#相对所请求根的边距

class 子智能体后代列举诊断(子智能体列举诊断):
    parentId:str
    depth:int#相对所请求根的边距

子智能体后代列举条目=子智能体后代列举一次性|子智能体后代列举外部|子智能体后代列举可续运行|子智能体后代列举诊断
