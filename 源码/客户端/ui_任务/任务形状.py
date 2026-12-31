'后台任务的数据形状、线协议读法、状态点与展示文案'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from .异常 import 断言穷尽#闭合状态走到表外

__all__=[
    '作业','作业视图','停止阶段','任务列表快照','任务列表规格',
    '读作业','读作业视图','读任务快照','读任务列表规格',
    '点状态','状态词','时长文','展示文','空作业',
]

空作业=()


@数据类(frozen=True)
class 作业:
    '''一条后台作业的只读形状。
    label、kind、status、startedAt 与 id 是线协议必有的键。
    finishedAt 缺席或为 None 时按开始时刻算。
    progress 优先于 detail；两者都缺席时没有细节。
    output.total 缺席或不是 dict 时输出总数是零。
    '''
    标识:str
    标签:str
    种类:str
    状态:str
    开始:int
    完结:int|None
    细节:object|None
    输出总数:int

    def 进行中(自身)->bool:
        '运行中或正在停止'
        return 自身.状态=='running' or 自身.状态=='stopping'

    def 可观测(自身)->bool:
        '进行中，或已经留下保留输出'
        if 自身.进行中():
            return True
        return 自身.输出总数>0

    def 序(自身)->tuple:
        '进行中按开始升序，已结束按完结降序，同一毫秒再按开始'
        if 自身.进行中():
            return (0,自身.开始,0)
        if 自身.完结 is None:
            完结=自身.开始
        else:
            完结=自身.完结
        return (1,-完结,自身.开始)


@数据类(frozen=True)
class 作业视图:
    '一条作业的实时输出。缺口表示较早输出被丢弃，断流是错误原文'
    文本:str=''
    缺口:bool=False
    断流:object|None=None


@数据类(frozen=True)
class 停止阶段:
    '两击停止的当前阶段。state 取 armed、pending 或 failed'
    作业标识:str
    状态:str


@数据类(frozen=True)
class 任务列表快照:
    '会话作业与本会话观察快照归一后的只读形状'
    行表:tuple
    观测:dict


@数据类(frozen=True)
class 任务列表规格:
    '这一轮要读的会话、作业服务与三个回调。三个回调缺席时不响应'
    会话标识:object
    作业:object
    监视行:可调用|None=None
    观测行:可调用|None=None
    停止作业:可调用|None=None


def 读作业(项:object)->作业:
    '一条线协议作业只在这里读一次'
    if type(项) is not dict:
        raise TypeError('作业必须是 dict')
    标签=项['label']
    种类=项['kind']
    输出=项.get('output')
    输出总数=0
    if type(输出) is dict:
        输出总数=输出.get('total') or 0
    细节=项.get('progress')
    if 细节 is None:
        细节=项.get('detail')
    return 作业(
        标识=str(项['id']),
        标签='' if 标签 is None else str(标签),
        种类='' if 种类 is None else str(种类),
        状态=str(项['status']),
        开始=项['startedAt'],
        完结=项.get('finishedAt'),
        细节=细节,
        输出总数=输出总数,
    )


def 读作业视图(原文:object)->作业视图:
    '一条观察快照只在这里读一次'
    if type(原文) is not dict:
        raise TypeError('作业视图必须是 dict')
    文本=原文.get('text')
    return 作业视图(
        文本='' if 文本 is None else str(文本),
        缺口=原文.get('gapBefore') is True,
        断流=原文.get('error'),
    )


def 读任务快照(快照:object,会话标识:object)->任务列表快照:
    '名册与观察快照只在这里读一次'
    if type(快照) is not dict:
        return 任务列表快照(行表=空作业,观测={})
    行表=空作业
    各行=快照.get('rows')
    if type(各行) is dict:
        原文=各行.get(会话标识)
        if 原文 is not None:
            if type(原文) not in (list,tuple):
                raise TypeError('会话作业必须是 list 或 tuple')
            行表=tuple(读作业(项) for 项 in 原文)
    观测={}
    观测原文=快照.get('observed')
    if type(观测原文) is dict:
        for 键,值 in 观测原文.items():
            if 值 is not None:
                观测[str(键)]=读作业视图(值)
    return 任务列表快照(行表=行表,观测=观测)


def 读任务列表规格(属性:object)->任务列表规格:
    '份额只在这里读一次。作业对象缺席时抛 KeyError，宿主必须给'
    if type(属性) is not dict:
        raise TypeError('任务列表动作份额必须是 dict')
    return 任务列表规格(
        会话标识=属性.get('sessionId'),
        作业=属性['作业'],
        监视行=属性.get('watchRows'),
        观测行=属性.get('observe'),
        停止作业=属性.get('killJob'),
    )


def 点状态(状态:str)->str:
    '作业状态到状态点颜色'
    if 状态=='running':
        return 'ongoing'
    if 状态=='stopping' or 状态=='killed':
        return 'warning'
    if 状态=='completed':
        return 'done'
    if 状态=='failed':
        return 'error'
    断言穷尽(状态)


def 状态词(状态:str)->str:
    '作业状态的说明'
    if 状态=='running':
        return '运行中'
    if 状态=='stopping':
        return '正在停止'
    if 状态=='completed':
        return '已完成'
    if 状态=='killed':
        return '已取消'
    if 状态=='failed':
        return '已失败'
    断言穷尽(状态)


def 时长文(作业项:作业,现在:int)->str:
    '把经过时间写成秒、分秒或时分'
    if 作业项.进行中():
        经过=现在-作业项.开始
    elif 作业项.完结 is None:
        经过=0
    else:
        经过=作业项.完结-作业项.开始
    总秒=经过//1000
    if 总秒<0:
        总秒=0
    秒=总秒%60
    分=(总秒//60)%60
    时=总秒//3600
    if 时>0:
        return f'{时}小时{分}分'
    if 分>0:
        return f'{分}分{秒}秒'
    return f'{秒}秒'


def 展示文(作业项:作业)->str:
    '已结束行：有细节用细节，否则用状态词'
    if 作业项.细节 is None:
        return 状态词(作业项.状态)
    return str(作业项.细节)
