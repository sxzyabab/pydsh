'SQLite 存储后端的物理布局：库文件权限、journal 模式、单元元数据表'
from __future__ import annotations
lazy import os,sqlite3
lazy from ..存储 import 版本不匹配错误
__all__=['存储sqlite结构版本','打开数据库','记录表名工具']

存储sqlite结构版本=1#user_version。和每个单元自己的 version 不是一回事

def 创建数据库文件(路径:str):
    '独占创建库文件。已经存在时保留原权限'
    try:
        描述符=os.open(路径,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        os.close(描述符)
    except FileExistsError:
        return

def 配置数据库(连接:object,日志模式值:str):
    '打开外键和 journal，建元数据表。user_version 为 0 时最后才盖戳，中途失败的库可以重开重试'
    连接.execute('PRAGMA foreign_keys = ON')
    连接.execute('PRAGMA journal_mode = '+日志模式值.upper())
    行=连接.execute('PRAGMA user_version').fetchone()
    盘上版本=行[0]
    if 盘上版本 not in (0,存储sqlite结构版本):
        raise 版本不匹配错误(
            f'库结构版本 {盘上版本} 与本构建 {存储sqlite结构版本} 不兼容',
        )
    连接.executescript('''
        CREATE TABLE IF NOT EXISTS units (
            name    TEXT PRIMARY KEY,
            version INTEGER NOT NULL
        ) STRICT;
        CREATE TABLE IF NOT EXISTS unit_globals (
            unit  TEXT PRIMARY KEY REFERENCES units(name),
            value TEXT NOT NULL
        ) STRICT;
    ''')
    if 盘上版本==0:
        连接.execute('PRAGMA user_version = '+str(存储sqlite结构版本))
    连接.commit()

def 打开数据库(路径:str,日志模式值:str='wal')->object:
    '打开库。`:memory:` 不做目录和权限准备。日志模式值已由配置里的枚举字段核过'
    实际=路径 if 路径==':memory:' else os.path.abspath(路径)
    if 实际!=':memory:':
        os.makedirs(os.path.dirname(实际) or '.',exist_ok=True)
        创建数据库文件(实际)
    连接=sqlite3.connect(实际,check_same_thread=False)
    连接.isolation_level=None#自己写 BEGIN/COMMIT，避免驱动再包一层隐式事务
    try:
        配置数据库(连接,日志模式值)
    except Exception:
        连接.close()
        raise
    return 连接

class 记录表名工具:
    '按单元名和表名拼出 SQLite 物理表名'

    @staticmethod
    def 记录表名(单元:str,表:str)->str:
        '物理表名。两段都已经过单元名正则，可以拼进 SQL'
        return 'u_'+单元+'_'+表

