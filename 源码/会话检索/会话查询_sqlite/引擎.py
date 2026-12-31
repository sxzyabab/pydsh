'SQLite FTS5 会话检索服务：打开索引、串行化、对账后查询'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import threading
lazy import uuid
lazy import os,sqlite3
lazy from dataclasses import replace as 替换
lazy from ...依赖.cordis import 服务
lazy from ..会话查询 import (
    会话查询已中止,会话查询索引失败,会话搜索未启用,会话不存在,
    会话查询引擎,会话查询过滤非法,查询过滤,
)
lazy import re
lazy from ...基础设施.通用工具 import utf8字节数
lazy from .查询 import 检索查询工具,会话检索请求,事件检索请求,FTS高亮开始,FTS高亮结束
lazy from .观察 import 持久化绑定,目标观察
lazy from .模式 import (
    日志模式,会话查询sqlite应用标识,会话查询sqlite模式版本,
)
lazy from .异常 import 会话查询sqlite错误,去掉绝对路径
lazy from .检索数据 import (
    检索配置,游标载荷,事件命中,会话命中,检索页,
    检索数据工具,配置非法,
)
lazy from .索引对账 import 索引对账工具
lazy from .检索查询 import 检索查询包装工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['Sqlite会话查询引擎','默认']

class Sqlite会话查询引擎(会话查询引擎):
    '在优先活会话语料上用 SQLite FTS5 做全文检索'
    依赖=['sessions']#与其它后端一样只依赖会话运行时
    Config=检索配置

    def __init__(自身,上下文:上下文,配置:检索配置):
        '构造 SQLite 检索后端'
        super().__init__(上下文,配置.转字典())
        自身.配置=配置
        自身._实例=str(uuid.uuid4())
        自身._就绪=False
        自身._库=None
        自身._持久化绑定=持久化绑定(object(),None)
        自身._上次持久化身份=None
        自身._持久化纪元=0
        自身._全局世代=0
        自身._本地世代=0
        自身._已关闭=False
        自身._锁=threading.Lock()
        def 持久化安装(子上下文:上下文)->可调用:
            '记下当前持久化服务'
            服务实例=子上下文.sessionPersistence
            绑定=持久化绑定(object(),服务实例)
            自身._持久化绑定=绑定
            def 摘掉():
                # 只清这次装上的绑定，后来换上的不能清
                if 自身._持久化绑定 is 绑定:
                    自身._持久化绑定=持久化绑定(object(),None)
            return 摘掉
        纤程=上下文.依赖启动(['sessionPersistence'],持久化安装)
        def 创建拆除()->可调用:
            '返回拆除可选持久化 fiber 的清理器'
            def 拆除纤程():
                纤程.拆除()
            return 拆除纤程
        上下文.副作用(创建拆除,'sessionQuerySqlite.optionalPersistence')
        def 创建关闭()->可调用:
            '返回关闭索引的清理器'
            def 关闭():
                自身.关闭()
            return 关闭
        上下文.副作用(创建关闭,'sessionQuerySqlite.close')
        自身.__dict__[服务.初始化]=自身._初始化#Cordis 用 Service.init 这个槽

    def _初始化(自身):
        '启动时按 openAt 打开索引'
        if 自身.配置.打开时机=='startup':
            自身._确保就绪(None)

    def 搜索会话(自身,请求:dict,执行上下文:object=None)->检索页:
        '跨会话 FTS 检索'
        自身._校验检索已启用()
        会话过滤器=查询过滤.物化会话过滤器(请求['sessionFilters'] if 'sessionFilters' in 请求 and 请求['sessionFilters'] is not None else [])
        事件过滤器=检索查询工具.物化元数据过滤器(请求['eventFilters'] if 'eventFilters' in 请求 and 请求['eventFilters'] is not None else [])
        归一请求=会话检索请求(
            查询文本=检索查询工具.归一化查询(请求['query']),
            会话过滤器=会话过滤器,
            事件过滤器=事件过滤器,
            页大小=检索查询工具.归一化限制(请求['limit'] if 'limit' in 请求 else None,自身.配置),
            游标=检索查询工具.物化游标(请求['cursor'] if 'cursor' in 请求 else None),
        )
        信号=None
        def 搜索会话页():
            '执行一页会话检索'
            return 自身._搜索会话页(归一请求,信号)
        return 自身._串行化(信号,搜索会话页)

    def 搜索事件(自身,请求:dict,执行上下文:object=None)->检索页:
        '单会话 FTS 检索'
        自身._校验检索已启用()
        if 'sessionId' not in 请求 or not isinstance(请求['sessionId'],str):
            raise 会话查询过滤非法('session-search 的会话 id 必须是文本')
        归一请求=事件检索请求(
            会话标识=请求['sessionId'],
            查询文本=检索查询工具.归一化查询(请求['query']),
            过滤器=检索查询工具.物化元数据过滤器(请求['filters'] if 'filters' in 请求 and 请求['filters'] is not None else []),
            页大小=检索查询工具.归一化限制(请求['limit'] if 'limit' in 请求 else None,自身.配置),
            游标=检索查询工具.物化游标(请求['cursor'] if 'cursor' in 请求 else None),
        )
        信号=None
        def 搜索事件页():
            '执行一页事件检索'
            return 自身._搜索事件页(归一请求,信号)
        return 自身._串行化(信号,搜索事件页)

    def 关闭(自身):
        '关闭索引'
        with 自身._锁:
            自身._已关闭=True
            if 自身._库 is not None:
                自身._库.close()
                自身._库=None
        return None

    def _校验检索已启用(自身):
        'openAt never 时拒绝全文检索'
        if 自身.配置.打开时机!='never':
            return
        raise 会话搜索未启用(
            '会话搜索已禁用：此部署把 session-query 索引的 openAt 配成了 "never"',
        )

    def _串行化(自身,信号:object,操作:可调用)->object:
        '串行执行检索操作'
        if 自身._已关闭:
            raise 检索数据工具.索引已关闭()
        # 关闭也拿这把锁，进锁后再看一次，避免刚判开着就被关
        with 自身._锁:
            if 自身._已关闭:
                raise 检索数据工具.索引已关闭()
            return 操作()

    def _确保就绪(自身,信号:object):
        '惰性打开索引'
        if 自身._就绪:
            return
        try:
            路径=自身.配置.路径
            日志模式值=自身.配置.日志方式
            if 日志模式值 not in 日志模式:
                raise 会话查询sqlite错误('session-query-sqlite：非法的 journalMode '+repr(日志模式值))
            if 路径==':memory:':
                实际=路径
            else:
                实际=os.path.abspath(路径)
            # 文件库先建父目录，再独占创建还没有的库文件
            if 实际!=':memory:':
                try:
                    os.makedirs(os.path.dirname(实际) or '.',exist_ok=True)
                    try:#O_EXCL 等价于独占创建
                        描述符=os.open(实际,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
                        os.close(描述符)
                    except FileExistsError:
                        pass#已存在就保留原来的 mode
                    except OSError as 错误:
                        if getattr(错误,'errno',None)!=17:#17 是 EEXIST
                            raise 会话查询sqlite错误(str(错误)) from None#说明里不能带路径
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
                行列表=连接.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT GLOB 'sqlite_*' ORDER BY name",
                ).fetchall()
                用户表列表=[]
                for 行 in 行列表:
                    用户表列表.append(行[0])
                if 应用id!=0 and 应用id!=会话查询sqlite应用标识:
                    raise 会话查询sqlite错误('session-search 数据库属于另一个应用')
                if 应用id==0 and len(用户表列表)>0:
                    raise 会话查询sqlite错误('session-search 数据库不是空库，也不是可识别的派生索引')
                派生用户表=set([
                    'search_state','persisted_sessions','persisted_docs',
                    'persisted_docs_data','persisted_docs_idx','persisted_docs_content',
                    'persisted_docs_docsize','persisted_docs_config',
                ])
                if 应用id==会话查询sqlite应用标识:
                    未知=[]
                    for 名称 in 用户表列表:
                        if 名称 not in 派生用户表:
                            未知.append(名称)
                    if len(未知)>0:
                        raise 会话查询sqlite错误('session-search 数据库含有无法识别的用户表：'+', '.join(未知))
                    if 版本!=会话查询sqlite模式版本:
                        for 名称 in 用户表列表:
                            引号=chr(34)
                            连接.execute('DROP TABLE IF EXISTS '+引号+名称.replace(引号,引号+引号)+引号)
                        连接.execute('PRAGMA user_version = 0')
                # 校验通过之后才改 journal，并补上持久表和临时表
                连接.execute('PRAGMA journal_mode = '+日志模式值.upper())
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
                连接.commit()
                自身._库=连接
            except BaseException as 错误:#含 KeyboardInterrupt，失败也要先关连接
                连接.close()
                if isinstance(错误,(KeyboardInterrupt,SystemExit,会话查询sqlite错误)):
                    raise
                if 去掉绝对路径(错误)!=str(错误).strip():
                    raise 会话查询sqlite错误(str(错误)) from None
                raise
            行=自身._库.execute('SELECT global_generation FROM search_state WHERE singleton = 1').fetchone()
            # 打开时本地世代先与库里的全局世代对齐
            自身._全局世代=行['global_generation']
            自身._本地世代=行['global_generation']
            自身._就绪=True
        except BaseException as 错误:
            # 取消不包装，其余打开失败都记成索引失败
            if isinstance(错误,会话查询已中止):
                raise 错误
            raise 会话查询索引失败(
                f'session-search SQLite 索引打开失败：{检索数据工具.错误详情(错误)}',
                原因=错误,
            )

    def _搜索会话页(自身,归一请求:会话检索请求,信号:object)->检索页:
        '执行一页会话检索'
        自身._确保就绪(信号)
        持久绑定=索引对账工具.对账(自身,信号)
        世代=str(自身._全局世代)
        指纹=检索查询工具.请求指纹(归一请求)
        偏移=0 if 归一请求.游标 is None else 检索查询包装工具.解码游标(归一请求.游标,自身._实例,'sessions',指纹,世代)
        选中=检索查询包装工具.选中文档sql()
        会话where=检索查询工具.构建会话Where(归一请求.会话过滤器)
        事件where=检索查询工具.构建事件Where(归一请求.事件过滤器)
        检索查询工具.校验Fts5外层谓词数(会话where.外层谓词数+事件where.外层谓词数)
        条件=[会话where.条件片段,事件where.条件片段]
        条件文本=' AND '.join([片段 for 片段 in 条件 if 片段])
        绑定=[
            *检索查询包装工具.选中文档参数(归一请求.查询文本,持久绑定.服务 is not None),
            *会话where.绑定参数,*事件where.绑定参数,
            归一请求.页大小+1,偏移,
        ]
        检索查询工具.校验可移植绑定数(len(绑定))
        # 每个会话只留匹配次数最高的一条文档
        语句=f'''
        {选中},
        filtered AS (
          SELECT * FROM matched {'' if 条件文本=='' else f'WHERE {条件文本}'}
        ),
        ranked AS (
          SELECT *, ROW_NUMBER() OVER (
            PARTITION BY session_id
            ORDER BY match_count DESC, document_length ASC, time DESC, seq DESC
          ) AS event_rank
          FROM filtered
        )
        SELECT * FROM ranked
        WHERE event_rank = 1
        ORDER BY match_count DESC, document_length ASC, time DESC, session_id ASC, seq DESC
        LIMIT ? OFFSET ?
    '''
        行列表=自身._库.execute(语句,绑定).fetchall()
        def 会话下一游标(游标偏移:int)->str:
            '编码会话续页游标'
            return 检索查询包装工具.编码游标(游标载荷(
                1,自身._实例,'sessions',指纹,世代,游标偏移,
            ).转字典())
        return 检索查询包装工具.分页(行列表,归一请求.页大小,自身._会话命中,会话下一游标,偏移)

    def _搜索事件页(自身,归一请求:事件检索请求,信号:object)->检索页:
        '执行一页事件检索'
        自身._确保就绪(信号)
        持久绑定=索引对账工具.对账(自身,信号)
        目标=自身._目标观察(归一请求.会话标识,持久绑定)
        指纹=检索查询工具.请求指纹(归一请求)
        偏移=0 if 归一请求.游标 is None else 检索查询包装工具.解码游标(归一请求.游标,自身._实例,'events',指纹,目标.世代标识)
        选中=检索查询包装工具.选中文档sql()
        事件where=检索查询工具.构建事件Where(归一请求.过滤器)
        检索查询工具.校验Fts5外层谓词数(1+事件where.外层谓词数)
        条件=['session_id = ?',事件where.条件片段]
        条件文本=' AND '.join([片段 for 片段 in 条件 if 片段])
        绑定=[
            *检索查询包装工具.选中文档参数(归一请求.查询文本,持久绑定.服务 is not None),
            归一请求.会话标识,*事件where.绑定参数,
            归一请求.页大小+1,偏移,
        ]
        检索查询工具.校验可移植绑定数(len(绑定))
        语句=f'''
        {选中}
        SELECT * FROM matched
        WHERE {条件文本}
        ORDER BY match_count DESC, document_length ASC, time DESC, seq DESC
        LIMIT ? OFFSET ?
    '''
        行列表=自身._库.execute(语句,绑定).fetchall()
        def 事件下一游标(游标偏移:int)->str:
            '编码事件续页游标'
            return 检索查询包装工具.编码游标(游标载荷(
                1,自身._实例,'events',指纹,目标.世代标识,游标偏移,
            ).转字典())
        页=检索查询包装工具.分页(行列表,归一请求.页大小,自身._事件命中,事件下一游标,偏移)
        return 替换(页,会话头=目标.会话头,带会话头=True)

    def _目标观察(自身,会话号:str,持久化绑定:持久化绑定)->目标观察:
        '取目标会话头与游标世代'
        库=索引对账工具.要求库(自身)
        活行=库.execute('''
            SELECT id AS session_id, version, created_at, cwd, parent_session, seed_length, delegation_depth, agent_preset, generation
            FROM temp.live_sessions WHERE id = ?
        ''',(会话号,)).fetchone()
        if 活行 is not None:
            return 目标观察(索引对账工具.行头(活行),f'live:{活行["generation"]}')
        # 持久世代带上纪元，换了持久化服务之后旧游标会过期
        if 持久化绑定.服务 is not None:
            持久行=库.execute('''
                SELECT id AS session_id, version, created_at, cwd, parent_session, seed_length, delegation_depth, agent_preset, generation
                FROM persisted_sessions WHERE id = ?
            ''',(会话号,)).fetchone()
            if 持久行 is not None:
                return 目标观察(
                    索引对账工具.行头(持久行),f'persisted:{自身._持久化纪元}:{持久行["generation"]}')
        raise 会话不存在(f'会话 {会话号!r} 不存在')

    def _会话命中(自身,行:object)->会话命中:
        '行→会话命中'
        return 会话命中(索引对账工具.行头(行),行['live']==1,行['persisted']==1,自身._事件命中(行))

    def _事件命中(自身,行:object)->事件命中:
        '行→事件命中'
        标记文本=行['marked_text']
        最大字节=自身.配置.摘要码点
        字符列表=[]
        匹配起点=None
        单空白=re.compile(r'\s',re.ASCII)
        for 字符 in 标记文本:
            if 字符==FTS高亮开始:
                if 匹配起点 is None:
                    匹配起点=utf8字节数(''.join(字符列表))
                continue
            if 字符==FTS高亮结束:
                continue
            if 单空白.match(字符) is not None:
                if len(字符列表)>0 and 字符列表[-1]!=' ':
                    字符列表.append(' ')
            else:
                字符列表.append(字符)
        if len(字符列表)>0 and 字符列表[-1]==' ':
            字符列表.pop()
        干净文本=''.join(字符列表)
        if 匹配起点 is None:
            匹配起点=0
        总字节=utf8字节数(干净文本)
        if 总字节<=最大字节:
            摘要=干净文本
        elif 最大字节==1:
            摘要='…'
        else:
            匹配索引=min(匹配起点,max(0,总字节-1))
            起点=max(0,匹配索引-最大字节//3)
            前缀='…' if 起点>0 else ''
            后缀='…'
            内容长度=最大字节-utf8字节数(前缀)-utf8字节数(后缀)
            if 内容长度<1:
                起点=匹配索引
                后缀=''
                内容长度=最大字节-utf8字节数(前缀)
            elif 匹配索引>=起点+内容长度:
                起点=匹配索引-内容长度+1
            终点=min(总字节,起点+内容长度)
            if 终点==总字节:
                后缀=''
                内容长度=最大字节-utf8字节数(前缀)
                起点=max(0,终点-内容长度)
                终点=min(总字节,起点+内容长度)
            用过字节=0
            跳过=0
            截取=''
            for 字符 in 干净文本:
                宽=utf8字节数(字符)
                if 跳过+宽<=起点:
                    跳过+=宽
                    continue
                if 用过字节+宽>终点-起点:
                    break
                截取+=字符
                用过字节+=宽
            摘要=前缀+截取+后缀
        return 事件命中(
            行['session_id'],行['seq'],行['type'],行['time'],行['surface'],
            摘要,
        )

default=Sqlite会话查询引擎
