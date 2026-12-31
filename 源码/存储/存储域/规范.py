'域声明。域规格用关键字直接构造，构造时校验'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy import pydantic#模型类判定
lazy from ..存储 import 单元名正则,键值单元描述符
lazy from .异常 import 域介质不支持错误,域记录非法错误
__all__=['域表','全局槽','域声明','是否pydantic模式','已存值校验工具','校验函数模式']


def 是否pydantic模式(模式:object)->bool:
    '只认 pydantic 模型类，实例与字段对象都不算'
    return isinstance(模式,type) and issubclass(模式,pydantic.BaseModel)


@数据类(frozen=True)
class 校验函数模式:
    '''把「一个函数校验一份值」显式声明成值模式。

    存储层只认 pydantic 模型类、解析数据类与这个包装，不对任意可调用做猜测。'''
    校验:object

    def __post_init__(自身):
        '必须是可调用'
        if not callable(自身.校验):
            raise 域介质不支持错误('校验函数模式必须包一个可调用')


class 已存值校验工具:
    '按模式校验一条已存值，交出下游该拿到的东西'

    @staticmethod
    def 校验已存值(模式:object,原始:object)->object:
        '''按模式校验一条已存值，交出下游该拿到的东西。失败原样抛出。

        只认三种模式：pydantic 模型类、解析数据类生成的类、校验函数模式。'''
        if 是否pydantic模式(模式):#pydantic 模型：校验后交回字典，存储层的消费方一律按原键读
            return 模式.model_validate(原始).model_dump(by_alias=True,exclude_unset=True)
        if getattr(模式,'__解析数据类__',False):
            return 模式.解析(原始).转字典()
        if type(模式) is 校验函数模式:
            return 模式.校验(原始)
        raise 域介质不支持错误(
            f'值模式必须是 pydantic 模型类、解析数据类或 校验函数模式，实际是 {模式!r}')



class 已存值解析工具:
    '把 schema 的几种校验入口收成一次读取。失败一律变成域记录非法错误'

    @staticmethod
    def 读取(模式:object,域名:str,槽位:str,原始:object)->object:
        '按 schema 读一条已存值。槽位只进错误消息，指出是全局槽还是哪张表的哪条记录'
        try:
            return 已存值校验工具.校验已存值(模式,原始)
        except Exception as 错误:
            raise 域记录非法错误(
                f"域 '{域名}' 的已存{槽位}不符合 schema",
            ) from 错误


@数据类(frozen=True)
class 域表:
    '一张表的声明。值模式在从介质读回时校验值'
    值模式:object

    def 解析已存(自身,域名:str,表名:str,键:str,原始:object)->object:
        '读一条已存记录。失败变成域记录非法错误'
        return 已存值解析工具.读取(
            自身.值模式,域名,f"表 '{表名}' 的记录 '{键}'",原始,
        )


@数据类(frozen=True)
class 全局槽:
    '全局单例的声明。初始值在介质还没有写过时使用，并不立刻落盘'
    模式:object
    初始值:object

    def 解析已存(自身,域名:str,原始:object)->object:
        '读一条已存全局值。失败变成域记录非法错误'
        return 已存值解析工具.读取(自身.模式,域名,'全局槽',原始)


@数据类(frozen=True)
class 域声明:
    '一个域的身份、版本与记录模式。构造时立即校验，不合法抛域介质不支持错误；表声明项是表名与域表声明的有序对'
    名称:str
    版本:int
    表声明项:tuple
    布局:str|None=None
    兼容版本:tuple=()
    坏记录策略:str|None=None
    全局:全局槽|None=None

    def __post_init__(自身):
        '校验名称、版本、兼容版本、布局、坏记录策略、表名与全局槽'
        if 单元名正则.fullmatch(自身.名称) is None:
            raise 域介质不支持错误(f"域名 '{自身.名称}' 必须匹配 {单元名正则.pattern}")
        if isinstance(自身.版本,bool) or not isinstance(自身.版本,int) or 自身.版本<0:
            raise 域介质不支持错误(f"域 '{自身.名称}' 的版本必须是非负整数，实际为 {自身.版本}")
        for 项 in 自身.兼容版本:
            if isinstance(项,bool) or not isinstance(项,int) or 项<0 or 项>=自身.版本:
                raise 域介质不支持错误(
                    f"域 '{自身.名称}' 的 compatibleVersions 必须是小于版本 {自身.版本} 的非负整数，实际为 {项}",
                )
        if 自身.布局 is not None and 自身.布局 not in ('single','per-record'):
            raise 域介质不支持错误(
                f"域 '{自身.名称}' 的 layout 必须是 'single' 或 'per-record'，实际为 {自身.布局}",
            )
        if 自身.坏记录策略 is not None and 自身.坏记录策略!='backup-and-skip':
            raise 域介质不支持错误(
                f"域 '{自身.名称}' 的 invalidRecords 只能是 'backup-and-skip'，实际为 {自身.坏记录策略}",
            )
        for 表名,_ in 自身.表声明项:
            if 单元名正则.fullmatch(表名) is None:
                raise 域介质不支持错误(f"域 '{自身.名称}' 的表名 '{表名}' 必须匹配 {单元名正则.pattern}")
        if 自身.全局 is not None:
            #None 是从未写入。schema 若把 None 解析成功，存进去的 null 再打开会变回初始值
            try:
                已存值校验工具.校验已存值(自身.全局.模式,None)
            except Exception:
                接受空=False
            else:
                接受空=True
            if 接受空:
                raise 域介质不支持错误(
                    f"域 '{自身.名称}' 的全局 schema 不能接受 null：null 表示介质从未写入，存进去的 null 无法和缺席区分",
                )

    def 描述符(自身)->键值单元描述符:
        '交给后端 open 的描述符'
        return 键值单元描述符(
            自身.名称,
            自身.版本,
            [名称 for 名称,_ in 自身.表声明项],
            自身.全局 is not None,
            自身.布局,
            自身.兼容版本,
        )
