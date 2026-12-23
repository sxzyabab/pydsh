'SQLite 存储后端：一个库文件放下所有被路由过来的单元'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
from ..存储 import 版本不匹配错误
from ..存储 import 存储后端
from ..存储 import 存储后端服务键
from . import 结构,单元
from .结构 import 打开数据库,记录表名,存储sqlite结构版本
from ...依赖.schemastery import 字符串字段,字典字段,枚举字段,数据校验错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..存储 import 键值单元描述符,键值单元

#memory 与 off 会丢掉耐久性，不收。合法值只在这一处声明
日志模式字段=枚举字段('wal','delete','truncate','persist',默认值='wal')
配置模式=字典字段(字典结构={
    'path':字符串字段(),
    'journalMode':日志模式字段,
})
配置=配置模式

__all__=[
    '结构','单元',
    '存储sqlite结构版本','日志模式字段','Sqlite存储后端',
    '配置','配置模式','存储sqlite插件',
]

class Sqlite存储后端(存储后端):
    '拥有一个 sqlite3 连接。回滚失败后，关闭前的读取、写入和打开都拒绝'
    def __init__(自身,配置值:dict):
        '配置值来自插件配置。journalMode 在这里用枚举字段核一次，打开数据库不再核'
        super().__init__()
        自身.kv=自身
        日志=配置值['journalMode'] if 'journalMode' in 配置值 else 'wal'
        #枚举字段.校验数据 会把入参换成父类的空返回，合法值也会被拒。合法值只声明在日志模式字段上
        if 日志 not in tuple(常量.常量值 for 常量 in 日志模式字段.常量表):
            raise 数据校验错误(f'journalMode {日志!r} 无效')
        自身._连接=打开数据库(配置值['path'],日志)
        自身._失败=None

    def open(自身,描述符:键值单元描述符)->键值单元:
        '建好记录表并返回单元。已接受的旧版本留到第一次改动时再改戳'
        if 自身._失败 is not None:
            raise 自身._失败
        释放=自身._占用(描述符,'sqlite 后端已关闭')
        #先对版本再补表；中途失败就回滚，回滚本身失败则原异常照抛
        try:
            行=自身._连接.execute('SELECT version FROM units WHERE name = ?',(描述符.名称,)).fetchone()
            if 行 is None:
                自身._连接.execute(
                    'INSERT INTO units (name, version) VALUES (?, ?)',
                    (描述符.名称,描述符.版本),
                )
                库存版本=描述符.版本
            elif 行[0] not in 描述符.接受版本():
                raise 版本不匹配错误(
                    f"单元 '{描述符.名称}' 的存盘版本 {行[0]} 与描述符版本 {描述符.版本} 不兼容",
                )
            else:
                库存版本=行[0]
            for 表 in 描述符.表名:
                物理=记录表名(描述符.名称,表)
                自身._连接.execute(
                    'CREATE TABLE IF NOT EXISTS "'+物理+'" (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT'
                )
            自身._连接.commit()
        except Exception:
            if 自身._连接.in_transaction:
                自身._连接.rollback()
            raise
        单元对象=单元.SqliteKv单元(
            自身._连接,描述符,库存版本,释放,自身._确保可用,自身._记下失败,
        )
        return 自身._登记(描述符.名称,单元对象)

    def close(自身):
        '先关单元，再关库。关单元失败也要关库'
        try:
            super().close()
        finally:
            自身._连接.close()

    def _确保可用(自身):
        if 自身._失败 is not None:
            raise 自身._失败

    def _记下失败(自身,错误:object):
        自身._失败=错误

class 存储sqlite插件:
    '在存储枢纽上注册 sqlite 后端，并提供对应的生命周期服务'
    依赖=['storage']
    Config=配置模式

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        后端=Sqlite存储后端(配置值)
        def 副作用()->可调用:
            '拆除时先注销名字，再关介质'
            注销=上下文.storage.backend.register('sqlite',后端)
            def 拆除():
                注销()
                后端.close()
            return 拆除
        上下文.副作用(副作用,'storage-sqlite.registerBackend')
        上下文.提供服务(存储后端服务键('sqlite'),后端)

default=存储sqlite插件