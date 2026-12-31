'SQLite 存储后端：一个库文件放下所有被路由过来的单元'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy from collections.abc import Callable as 可调用
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ..存储 import 版本不匹配错误
lazy from ..存储 import 存储后端
lazy from ..存储 import 存储后端键工具
lazy from . import 结构,单元
lazy from .结构 import 打开数据库,记录表名工具,存储sqlite结构版本
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..存储 import 键值单元描述符,键值单元

__all__=[
    '结构','单元',
    '存储sqlite结构版本','sqlite存储配置','Sqlite存储后端','存储sqlite插件',
]


class sqlite存储配置(BaseModel):
    'SQLite 后端的配置。path 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    path:str=Field(min_length=1,description='库文件的路径')
    日志模式:Literal['wal','delete','truncate','persist']=Field(
        'wal',alias='journalMode',
        description='日志模式。memory 与 off 会丢掉耐久性，不收')

class Sqlite存储后端(存储后端):
    '拥有一个 sqlite3 连接。回滚失败后，关闭前的读取、写入和打开都拒绝'
    def __init__(自身,配置值:sqlite存储配置):
        '配置值来自插件配置。日志模式已在模式里核过'
        super().__init__()
        自身.kv=自身
        自身._连接=打开数据库(配置值.path,配置值.日志模式)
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
                物理=记录表名工具.记录表名(描述符.名称,表)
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
    Config=sqlite存储配置

    def __init__(自身,上下文:上下文,配置值:sqlite存储配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        后端=Sqlite存储后端(自身.配置值)
        def 副作用()->可调用:
            '拆除时先注销名字，再关介质'
            注销=上下文.storage.backend.register('sqlite',后端)
            def 拆除():
                注销()
                后端.close()
            return 拆除
        上下文.副作用(副作用,'storage-sqlite.registerBackend')
        上下文.提供服务(存储后端键工具.存储后端服务键('sqlite'),后端)

default=存储sqlite插件