'完整后代列举：活优先会话观察、目录前序遍历与诊断行'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ....会话检索.会话查询 import 会话状态不可信
lazy from ..异常 import 子智能体错误,子智能体查询不可用,子智能体投影不可用,子智能体会话存储不可用
lazy from ..类型.投影类型 import 名录条目
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....会话检索.会话查询 import 会话观测

__all__=[
    '列举工具','列举后代',
    '子智能体列举条目','子智能体后代列举条目',
    '列举子体行','列举诊断行','后代列举子体行','后代列举诊断行',
]


@数据类(frozen=True)
class 列举子体行:
    '一条直接子体行'
    标识:str
    活动:str
    有子:bool
    模式:str
    标签:str|None=None
    种类:str='child'


@数据类(frozen=True)
class 列举诊断行:
    '一条读不到的直接子体'
    标识:str
    原因:str
    种类:str='diagnostic'


@数据类(frozen=True)
class 后代列举子体行:
    '一条后代子体行'
    标识:str
    活动:str
    有子:bool
    模式:str
    父标识:str
    深度:int
    标签:str|None=None
    种类:str='child'


@数据类(frozen=True)
class 后代列举诊断行:
    '一条读不到的后代'
    标识:str
    原因:str
    父标识:str
    深度:int
    种类:str='diagnostic'


子智能体列举条目=列举子体行|列举诊断行
子智能体后代列举条目=后代列举子体行|后代列举诊断行


def _名录值(观察:会话观测)->object:
    '从一次会话观察取出 subagentCatalog'
    投影=观察.投影
    if type(投影) is not dict:
        return None
    值=投影['values'] if 'values' in 投影 else 投影#活观察把投影包在 values 里
    if type(值) is not dict or 'subagentCatalog' not in 值:
        return None
    return 值['subagentCatalog']


def _名录行转列举(条目:名录条目,活动:str,有子:bool)->列举子体行:
    '把名录条目收成列举对象'
    return 列举子体行(条目.标识,活动,有子,条目.模式,条目.标签)


class 列举工具:
    '经活优先会话观察读取父的耐久直接子目录'

    @staticmethod
    def 列举子体(上下文:上下文,父会话标识:str,信号:object=None)->list:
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
            会话表=上下文.获取服务('sessions')
            结果=[]
            for 一行 in 条目:
                活动='inactive'
                名录行=名录条目.从原始(一行)#观察交回的是线协议名录行
                if 会话表 is not None and 会话表.获取(名录行.标识) is not None:
                    活动='running'
                结果.append(_名录行转列举(名录行,活动,False))
            return 结果
        finally:
            观察.关闭()


def 列举后代(上下文:上下文,根会话标识:str,信号:object=None)->list:
    '按父目录稳定前序走可达目录。外部是叶子；unknown 仍往下走并记 unsupported'
    会话表=上下文.获取服务('sessions')
    if 会话表 is None:
        raise 子智能体会话存储不可用(
            '列举子智能体需要会话存储（请加载 @deepseek-ai/dsh-session）',
        )
    #根的直接子按目录反序压栈，弹出后就是前序
    栈=[]
    for 条目 in reversed(列举工具.列举子体(上下文,根会话标识,信号)):
        栈.append((条目,根会话标识,1))
    访问过的标识=set([根会话标识])
    结果=[]
    while len(栈)>0:
        条目,父标识,深度=栈.pop()
        if 条目.标识 in 访问过的标识:
            continue
        访问过的标识.add(条目.标识)
        try:
            孩子们=[] if 条目.模式=='external' else 列举工具.列举子体(上下文,条目.标识,信号)
        except 子智能体错误:
            raise
        except BaseException as 错误:
            原因='corrupt' if isinstance(错误,会话状态不可信) else 'unavailable'
            结果.append(后代列举诊断行(条目.标识,原因,父标识,深度))
            continue
        #读子失败已停支；unknown 只记诊断，孩子仍压回栈
        if 条目.模式=='unknown':
            结果.append(后代列举诊断行(条目.标识,'unsupported',父标识,深度))
        else:
            活动='inactive' if 会话表.获取(条目.标识) is None else 'running'
            结果.append(后代列举子体行(
                条目.标识,活动,len(孩子们)>0,条目.模式,父标识,深度,条目.标签,
            ))
        for 孩子 in reversed(list(孩子们)):
            栈.append((孩子,条目.标识,深度+1))
    return 结果
