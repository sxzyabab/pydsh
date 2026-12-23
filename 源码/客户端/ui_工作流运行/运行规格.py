'工作流运行的数据形状、读入、披露推进与事实读取'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from collections.abc import Callable as 可调用

__all__=[
    '状态词','成员','阶段','运行数据','运行事实','披露','工作流运行规格',
    '读数据','读工作流运行规格','点状态','是异常','状态计数','成员数量',
    '初始披露','推进披露状态','运行读取',
]

状态词={
    'running':'运行中',
    'completed':'已完成',
    'failed':'失败',
    'cancelled':'已取消',
    'interrupted':'已中断',
}


@数据类(frozen=True)
class 成员:
    '一个阶段的成员。标签为空串时按空成员名显示'
    序号:object
    标签:str
    状态:str
    子标识:object


@数据类(frozen=True)
class 阶段:
    '一个阶段。名称缺席时是 None，空串按空阶段名显示'
    阶段键:object
    名称:object
    成员表:tuple


@数据类(frozen=True)
class 运行数据:
    '''一次工作流运行的聊天节点载荷。
    name、status、phases 是线协议必有的键。
    每个阶段有 key、phase、members。
    '''
    名称:str
    状态:str
    阶段表:tuple


@数据类(frozen=True)
class 运行事实:
    '这一轮的模式与成员数'
    模式:str
    成员数:int


@数据类(frozen=True)
class 披露:
    '一个披露头的开合'
    模式:str
    成员数:int
    打开:bool


@数据类(frozen=True)
class 工作流运行规格:
    '这一轮要读的会话、会话运行态与一个动作'
    会话标识:object
    会话面:object
    会话运行态:object
    打开会话:可调用|None=None


def 读数据(节点:object)->运行数据:
    '聊天节点载荷只在这里读一次'
    if type(节点) is not dict:
        raise TypeError('工作流节点必须是 dict')
    if type(节点.get('data')) is not dict:
        raise TypeError('工作流节点缺少 data')
    数据=节点['data']
    名称=str(数据['name'])
    状态=str(数据['status'])
    阶段原文=数据['phases']
    if type(阶段原文) not in (list,tuple):
        raise TypeError('工作流的 phases 必须是 list 或 tuple')
    阶段表=[]
    for 阶段项 in 阶段原文:
        阶段表.append(读阶段(阶段项))
    return 运行数据(名称=名称,状态=状态,阶段表=tuple(阶段表))


def 读阶段(阶段项:object)->阶段:
    '一个阶段只在这里读一次'
    if type(阶段项) is not dict:
        raise TypeError('工作流阶段必须是 dict')
    名称=阶段项.get('phase')
    成员原文=阶段项['members']
    if type(成员原文) not in (list,tuple):
        raise TypeError('工作流阶段的 members 必须是 list 或 tuple')
    成员表=[]
    for 成员项 in 成员原文:
        成员表.append(读成员(成员项))
    return 阶段(
        阶段键=阶段项['key'],
        名称=名称,
        成员表=tuple(成员表),
    )


def 读成员(成员项:object)->成员:
    '一个成员只在这里读一次'
    if type(成员项) is not dict:
        raise TypeError('工作流成员必须是 dict')
    if 成员项['label'] is None:
        标签=''
    else:
        标签=str(成员项['label'])
    return 成员(
        序号=成员项['seq'],
        标签=标签,
        状态=str(成员项['status']),
        子标识=成员项['childId'],
    )


def 读工作流运行规格(属性:object)->工作流运行规格:
    '份额只在这里读一次。会话面与 uiSession 缺席时抛 KeyError，宿主必须给'
    if type(属性) is not dict:
        raise TypeError('工作流运行面板份额必须是 dict')
    会话标识=属性.get('sessionId')
    打开会话=属性.get('openSession')
    return 工作流运行规格(
        会话标识=会话标识,
        会话面=属性['会话面'],
        会话运行态=属性['uiSession'],
        打开会话=打开会话,
    )


def 点状态(状态:str)->str:
    '取消和中断都是警告'
    if 状态=='running':
        return 'ongoing'
    if 状态=='completed':
        return 'done'
    if 状态=='failed':
        return 'error'
    if 状态=='cancelled' or 状态=='interrupted':
        return 'warning'
    return 状态


def 是异常(状态:str)->bool:
    '失败、取消、中断要撑开披露'
    return 状态=='failed' or 状态=='cancelled' or 状态=='interrupted'


def 状态计数(状态:str,数量:int)->str:
    '带数量的状态短语'
    return f'{状态词[状态]} {数量}'


def 成员数量(数量:int)->str:
    '成员数。中文里一条和多条是同一句'
    return f'{数量} 个成员'


def 初始披露(事实:运行事实)->披露:
    '干净默认收起，其余默认展开'
    return 披露(
        模式=事实.模式,
        成员数=事实.成员数,
        打开=事实.模式!='clean',
    )


def 推进披露状态(当前:披露,事实:运行事实)->披露:
    '事实没变就保持；干净时收起，异常或新一轮开始时展开'
    同样=当前.模式==事实.模式 and 当前.成员数==事实.成员数
    if 同样:
        return 当前
    if 事实.模式=='clean':
        return 披露(模式=事实.模式,成员数=事实.成员数,打开=False)
    if 当前.模式=='clean' or (事实.模式=='abnormal' and 当前.模式!='abnormal'):
        return 披露(模式=事实.模式,成员数=事实.成员数,打开=True)
    return 披露(模式=事实.模式,成员数=事实.成员数,打开=当前.打开)


class 运行读取:
    '从聊天节点与会话面读出阶段与可导航成员。混入 工作流运行面板，不带状态'

    def 读事实(自身,数据:运行数据):
        '从聊天节点、会话面与统一状态读出阶段与可导航成员'
        阶段数据=[]
        for 阶段项 in 数据.阶段表:
            事实=运行事实(
                模式=自身.阶段模式(阶段项),
                成员数=len(阶段项.成员表),
            )
            阶段数据.append((阶段项,事实))
        自身.阶段数据=tuple(阶段数据)
        活动=0
        for _,事实 in 阶段数据:
            活动=活动+事实.成员数
        自身.运行事实=运行事实(
            模式=自身.运行模式(数据.状态,阶段数据),
            成员数=活动,
        )
        规格=读工作流运行规格(自身.属性)
        自身.可导航=自身.选取(规格.会话面.list.取快照())

    def 阶段模式(自身,阶段项:阶段)->str:
        '异常优先，其次仍在跑，否则干净'
        for 成员项 in 阶段项.成员表:
            if 是异常(成员项.状态):
                return 'abnormal'
        for 成员项 in 阶段项.成员表:
            if 成员项.状态=='running':
                return 'running'
        return 'clean'

    def 运行模式(自身,状态:str,阶段数据:list)->str:
        '运行本身异常优先，其次仍在进行，最后看阶段'
        if 是异常(状态):
            return 'abnormal'
        for _,事实 in 阶段数据:
            if 事实.模式=='abnormal':
                return 'abnormal'
        if 状态=='running':
            return 'running'
        for _,事实 in 阶段数据:
            if 事实.模式=='running':
                return 'running'
        return 'clean'

    def 选取(自身,会话:dict)->dict:
        '仍在跑、父会话对得上、并且带有子身份的成员'
        结果={}
        子表=会话['byId']
        投影表=会话['projectionsBySession']
        规格=读工作流运行规格(自身.属性)
        父标识=规格.会话标识
        for 阶段项,事实 in 自身.阶段数据:
            for 成员项 in 阶段项.成员表:
                if 成员项.状态!='running':
                    continue
                子标识=成员项.子标识
                if 子标识 not in 子表:
                    continue
                子=子表[子标识]
                if 子['parentId']!=父标识:
                    continue
                if 子标识 not in 投影表:
                    continue
                值=投影表[子标识]['values']
                身份=值.get('subagent')
                if 身份 is None:
                    continue
                if 自身.子在跑(子):
                    结果[子标识]=身份['mode']
        return 结果

    def 子在跑(自身,子任务:dict)->bool:
        '快照没写就用会话行'
        规格=读工作流运行规格(自身.属性)
        快照=规格.会话运行态.读状态(子任务['id'])
        if 快照 == None:
            return 子任务['running'] is True
        if type(快照) is dict:
            if 快照.get('running') is None:
                return 子任务['running'] is True
            return 快照['running'] is True
        return 子任务['running'] is True
