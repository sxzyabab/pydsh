'子智能体管理器的数据形态、门闩与读取工具'
from __future__ import annotations
from concurrent.futures import Future as 未来,wait as 等待未来,FIRST_COMPLETED as 先完成一扇
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ....内核.会话 import 会话

__all__=[
    '激活宿主','本地创建','物化输入','物化中','关闭范围','驻留激活','关闭票',
    '空释放','门闩工具','会话头工具',
]

@数据类
class 激活宿主:
    '运行时交给管理器的三个回调'
    启动外部:object
    准备可续运行:object
    观察激活:object

@数据类
class 本地创建:
    '全新子会话才有。冷恢复没有这份'
    工作目录:object
    种子:object
    元数据:object
    继承事件数:int
    委托策略:object
    描述符:object

@数据类
class 物化输入:
    '一次物化的固定字段'
    种类:str
    子标识:str
    父智能体:object
    提供方:str
    投递:str='parent'
    创建:object=None
    智能体选项:object=None
    组合:object=None
    输出模式:object=None
    启动:object=None

@数据类
class 物化中:
    '正在物化的一条。谱系是 id，用来判断该不该拆'
    谱系:frozenset
    落定:object

@数据类
class 关闭范围:
    '一次排空根和它当时保留的成员 id'
    根激活:object
    成员:set

@数据类
class 驻留激活:
    '一条已发布或正在发布的激活。回执把结果门和拆除交给调用方'
    激活池:object
    释放槽:object
    子标识:str
    父智能体:object
    投递:str
    结果门:object
    种类:str
    谱系:frozenset
    观察者:object
    关闭中:object=None
    拥有的子:set=None
    已宣布:bool=False
    运行句柄:object=None
    句柄:object=None
    输出起点:object=None
    结构化:object=None
    失败于:object=None
    刷新门闩:object=None

@数据类
class 关闭票:
    '维护决定交回的关闭门闩'
    门闩:object

class 空释放:
    '没有所有权可放时的释放器，调用无副作用'
    def __call__(自身):
        '什么也不做'
        return None

class 门闩工具:
    '一次性结果门闩：干的一方写 Future，等的一方调 result'
    @staticmethod
    def 新门闩()->object:
        '尚未结算的 Future'
        return 未来()

    @staticmethod
    def 写入(门闩:object,值:object=None,错误:object=None):
        '工作线程写好结果后放开等待方。同一扇只结算一次'
        if 门闩.done():
            return
        if 错误 is not None:
            if isinstance(错误,BaseException):
                门闩.set_exception(错误)
            else:
                门闩.set_exception(RuntimeError(str(错误)))
            return
        门闩.set_result(值)

    @staticmethod
    def 读下(门闩:object)->object:
        '调用方等到结果。失败则抛出'
        return 门闩.result()

    @staticmethod
    def 等到(门闩:object):
        '等到这一扇放开。失败不在这里抛'
        等待未来((门闩,))

    @staticmethod
    def 等到任一(门闩列表:list):
        '任一门闩放开就返回。空列表立刻返回'
        if len(门闩列表)==0:
            return
        等待未来(门闩列表,return_when=先完成一扇)

    @staticmethod
    def 失败消息(错误:object)->str:
        '只取执行或拆除失败的外层文案'
        if isinstance(错误,BaseException):
            return str(错误)
        return 'unknown teardown failure'

class 会话头工具:
    '会话与耐久会话头的只读入口'
    @staticmethod
    def 序号(会话:会话)->int:
        '下一序号'
        return 会话.seq

    @staticmethod
    def 取(头:dict,字段名:str)->object:
        '会话头字段；缺席为 None'
        return 头[字段名] if 字段名 in 头 else None#头是映射
