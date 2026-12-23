'一次性会话全文只读模型的 SQLite 模式'
from __future__ import annotations
import os,sqlite3
from ...基础设施.通用工具 import 建私有目录
from .异常 import 会话查询sqlite错误,去掉绝对路径
__all__=[
    '会话查询sqlite应用标识',
    '会话查询sqlite模式版本',
    '会话查询sqlite错误',
    '日志模式','打开检索数据库',
]

会话查询sqlite模式版本=8
会话查询sqlite应用标识=0x44534851#防止把别的库当成这份派生索引重置
日志模式=('wal','delete','truncate','persist')
派生用户表=set([
    'search_state','persisted_sessions','persisted_docs',
    'persisted_docs_data','persisted_docs_idx','persisted_docs_content',
    'persisted_docs_docsize','persisted_docs_config',
])

def 创建数据库文件(路径:str):
    '独占创建缺失库文件；已存在则保留 mode'
    try:#O_EXCL 等价于独占创建
        描述符=os.open(路径,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)#0o600 只给所有者
        os.close(描述符)
    except FileExistsError:
        pass#已存在就保留原来的 mode
    except OSError as 错误:
        if getattr(错误,'errno',None)!=17:#17 是 EEXIST
            raise 会话查询sqlite错误(str(错误)) from None#说明里不能带路径

def 列出用户表(连接:object)->list:
    '列出非 sqlite_ 前缀的用户表'
    行列表=连接.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT GLOB 'sqlite_*' ORDER BY name",
    ).fetchall()
    名称列表=[]
    for 行 in 行列表:
        名称列表.append(行[0])
    return 名称列表

def 校验派生用户表(用户表列表:list):
    '拒绝带未知用户表的派生索引。说明不写库路径'
    未知=[]
    for 名称 in 用户表列表:
        if 名称 not in 派生用户表:
            未知.append(名称)
    if len(未知)>0:
        raise 会话查询sqlite错误('session-search 数据库含有无法识别的用户表：'+', '.join(未知))

def 引用标识符(标识文本:str)->str:
    'SQL 标识符引用'
    引号=chr(34)
    return 引号+标识文本.replace(引号,引号+引号)+引号

def 重置派生模式(连接:object,用户表列表:list):
    '丢弃不兼容派生表'
    for 名称 in 用户表列表:
        连接.execute('DROP TABLE IF EXISTS '+引用标识符(名称))
    连接.execute('PRAGMA user_version = 0')

def 确保持久模式(连接:object):
    '创建/校验持久层 schema'
    连接.execute('PRAGMA application_id = '+str(会话查询sqlite应用标识))
    连接.executescript('''
        CREATE TABLE IF NOT EXISTS search_state (
            singleton         INTEGER PRIMARY KEY CHECK (singleton = 1),
            global_generation INTEGER NOT NULL
        ) STRICT;
        INSERT OR IGNORE INTO search_state (singleton, global_generation) VALUES (1, 0);
        CREATE TABLE IF NOT EXISTS persisted_sessions (
            id             TEXT PRIMARY KEY,
            version        INTEGER NOT NULL,
            created_at     INTEGER NOT NULL,
            cwd            TEXT,
            parent_session TEXT,
            seed_length    INTEGER,
            delegation_depth INTEGER,
            agent_preset  TEXT,
            revision       TEXT NOT NULL,
            generation     INTEGER NOT NULL
        ) STRICT;
        CREATE VIRTUAL TABLE IF NOT EXISTS persisted_docs USING fts5(
            text,
            session_id UNINDEXED,
            seq UNINDEXED,
            type UNINDEXED,
            time UNINDEXED,
            surface UNINDEXED,
            codepoint_length UNINDEXED,
            tokenize = 'unicode61'
        );
    ''')
    连接.execute('PRAGMA user_version = '+str(会话查询sqlite模式版本))

def 确保临时模式(连接:object):
    '创建/校验连接级临时 schema'
    连接.executescript('''
        CREATE TEMP TABLE IF NOT EXISTS live_sessions (
            id             TEXT PRIMARY KEY,
            version        INTEGER NOT NULL,
            created_at     INTEGER NOT NULL,
            cwd            TEXT,
            parent_session TEXT,
            seed_length    INTEGER,
            delegation_depth INTEGER,
            agent_preset  TEXT,
            fingerprint    TEXT NOT NULL,
            persisted      INTEGER NOT NULL CHECK (persisted IN (0, 1)),
            generation     INTEGER NOT NULL
        ) STRICT;
        CREATE VIRTUAL TABLE IF NOT EXISTS temp.live_docs USING fts5(
            text,
            session_id UNINDEXED,
            seq UNINDEXED,
            type UNINDEXED,
            time UNINDEXED,
            surface UNINDEXED,
            codepoint_length UNINDEXED,
            tokenize = 'unicode61'
        );
    ''')

def 打开检索数据库(路径:str,日志模式值:str='wal')->object:
    '打开、校验并初始化持久与连接级临时 schema'
    if 日志模式值 not in 日志模式:
        raise 会话查询sqlite错误('session-query-sqlite：非法的 journalMode '+repr(日志模式值))
    if 路径==':memory:':
        实际=路径
    else:
        实际=os.path.abspath(路径)
    # 文件库先建父目录，再独占创建还没有的库文件
    if 实际!=':memory:':
        try:
            建私有目录(os.path.dirname(实际) or '.')
            创建数据库文件(实际)
        except 会话查询sqlite错误:
            raise
        except OSError as 错误:
            raise 会话查询sqlite错误(str(错误)) from None#说明里不能带路径
    连接=sqlite3.connect(实际,check_same_thread=False)
    连接.row_factory=sqlite3.Row
    try:
        # 空库或这份派生索引才能继续；别的应用直接拒绝
        应用行=连接.execute('PRAGMA application_id').fetchone()
        版本行=连接.execute('PRAGMA user_version').fetchone()
        if 应用行 is not None:
            应用id=应用行[0]
        else:
            应用id=0
        if 版本行 is not None:
            版本=版本行[0]
        else:
            版本=0
        用户表列表=列出用户表(连接)
        if 应用id!=0 and 应用id!=会话查询sqlite应用标识:
            raise 会话查询sqlite错误('session-search 数据库属于另一个应用')
        if 应用id==0 and len(用户表列表)>0:
            raise 会话查询sqlite错误('session-search 数据库不是空库，也不是可识别的派生索引')
        if 应用id==会话查询sqlite应用标识:
            校验派生用户表(用户表列表)
            if 版本!=会话查询sqlite模式版本:
                重置派生模式(连接,用户表列表)
        # 校验通过之后才改 journal，并补上持久表和临时表
        连接.execute('PRAGMA journal_mode = '+日志模式值.upper())
        确保持久模式(连接)
        确保临时模式(连接)
        连接.commit()
        return 连接
    except BaseException as 错误:#含 KeyboardInterrupt，失败也要先关连接
        连接.close()
        if isinstance(错误,(KeyboardInterrupt,SystemExit,会话查询sqlite错误)):
            raise
        if 去掉绝对路径(错误)!=str(错误).strip():
            raise 会话查询sqlite错误(str(错误)) from None
        raise
