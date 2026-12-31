'一个已打开的 SQLite 键值单元。值列是 JSON 文本，批量删除和版本改戳放在同一个事务里'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ..存储 import 介质格式错误,状态未知错误
lazy from ..存储 import 键值单元,单元快照
lazy from .结构 import 记录表名工具
if 仅类型检查:
    from ..存储 import 键值单元描述符
__all__=['SqliteKv单元']

@数据类
class 表语句:
    '一张物理表的写入、删除、查询三条 SQL'
    写入:str
    删除:str
    查询:str

class SqliteKv单元(键值单元):
    '连接属于后端，这里不关闭它。写顺序由调用方保证'
    def __init__(自身,连接:object,描述符:键值单元描述符,已存版本:int,关闭回调:可调用,确保可用:可调用,记回滚失败:可调用):
        super().__init__(描述符,关闭回调)
        自身._连接=连接
        自身._确保可用=确保可用
        自身._记回滚失败=记回滚失败
        #旧版本还能读，第一次真正改到行时才把 units.version 改成当前版本
        自身._需要盖戳=已存版本!=描述符.版本
        自身._sql={}
        for 表 in 描述符.表名:
            物理=记录表名工具.记录表名(描述符.名称,表)
            自身._sql[表]=表语句(
                'INSERT INTO "'+物理+'" (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value',
                'DELETE FROM "'+物理+'" WHERE key = ?',
                'SELECT key, value FROM "'+物理+'"',
            )
        if 描述符.有全局:
            自身._全局写入='INSERT INTO unit_globals (unit, value) VALUES (?, ?) ON CONFLICT(unit) DO UPDATE SET value = excluded.value'
            自身._全局读取='SELECT value FROM unit_globals WHERE unit = ?'
        else:
            自身._全局写入=None
            自身._全局读取=None

    def 全部读出(自身)->单元快照:
        '读出全部声明表和全局槽'
        自身._断言打开()
        表={}
        for 表名,语句 in 自身._sql.items():
            记录={}
            for 键,值文本 in 自身._连接.execute(语句.查询):
                记录[键]=自身._解析值(值文本,f"表 '{表名}' 键 '{键}'")
            表[表名]=记录
        全局=None
        if 自身._全局读取 is not None:
            行=自身._连接.execute(自身._全局读取,(自身.描述符.名称,)).fetchone()
            if 行 is not None:
                全局=自身._解析值(行[0],'全局槽')
        return 单元快照(表,全局)

    def 写记录(自身,表:str,键:str,值:object):
        '覆盖一条记录'
        自身._断言打开()
        语句=自身._语句(表).写入
        def 操作()->int:
            游标=自身._连接.execute(语句,(键,紧凑json编码(值)))
            return 游标.rowcount
        自身._写入(操作,成批=False)

    def 删记录(自身,表:str,键列表:list):
        '一个事务里删掉一批。空列表在确认表存在后直接返回，不开始事务'
        自身._断言打开()
        语句=自身._语句(表).删除
        if len(键列表)==0:
            return
        def 操作()->int:
            改动数=0
            for 键 in dict.fromkeys(键列表):
                游标=自身._连接.execute(语句,(键,))
                if 游标.rowcount>0:
                    改动数+=游标.rowcount
            return 改动数
        自身._写入(操作,成批=True)

    def 写全局(自身,值:object):
        '写入全局槽'
        自身._断言打开()
        if 自身._全局写入 is None:
            raise 介质格式错误(f"单元 '{自身.描述符.名称}' 未声明全局槽")
        语句=自身._全局写入
        def 操作()->int:
            游标=自身._连接.execute(语句,(自身.描述符.名称,紧凑json编码(值)))
            return 游标.rowcount
        自身._写入(操作,成批=False)

    def _解析值(自身,文本:str,槽:str)->object:
        try:
            return json.loads(文本)
        except json.JSONDecodeError as 错误:
            raise 介质格式错误(
                f"单元 '{自身.描述符.名称}' 在{槽}处的 JSON 无法解析",
                原因=错误,
            ) from 错误

    def _断言打开(自身):
        super()._断言打开()
        自身._确保可用()

    def _语句(自身,表:str)->表语句:
        if 表 not in 自身._sql:
            raise 介质格式错误(f"单元 '{自身.描述符.名称}' 未声明表 '{表}'")
        return 自身._sql[表]

    def _写入(自身,操作:可调用,成批:bool):
        '不需要改版本戳的单条写入直接执行。批量删除，或还盖着旧版本时，数据和版本戳同一个事务提交'
        if not 自身._需要盖戳 and not 成批:
            操作()
            return
        自身._连接.execute('BEGIN IMMEDIATE')
        try:
            改动数=操作()
            if 自身._需要盖戳 and 改动数>0:
                自身._连接.execute(
                    'UPDATE units SET version = ? WHERE name = ?',
                    (自身.描述符.版本,自身.描述符.名称),
                )
            自身._连接.commit()
            if 改动数>0:
                自身._需要盖戳=False
        except Exception as 错误:
            if not 自身._连接.in_transaction:
                raise
            try:
                自身._连接.rollback()
            except Exception as 回滚错误:
                失败=状态未知错误(
                    f"单元 '{自身.描述符.名称}' 写入与回滚都失败，后端已不可用，必须关闭后重开",
                    原因=回滚错误,
                )
                自身._记回滚失败(失败)
                raise 失败
            raise
