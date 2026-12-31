'SQLite 段的存取。事务、崩溃恢复与并发全交给 sqlite3，本模块只管语句与段链'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import json
import os
lazy import sqlite3#只在打开库时用
import threading
import uuid
from dataclasses import dataclass as 数据类
from ..会话持久化 import 持久化错误,会话持久化损坏错误,会话格式不支持错误,会话持久化未找到错误,会话已存在错误,会话快照
from ..会话持久化 import 存储契约工具
from .编解码 import sqlite编解码工具,建头文本,解码事件
from .帧 import 编码帧,解码帧,帧codec约束,帧载荷
if 仅类型检查:
    from ..会话持久化 import 会话快照 as 会话快照类型

__all__=['数据库','sqlite存储']

数据库格式版本=1#本后端私有 schema 版本。不兼容既不迁移也不重置，直接拒绝
应用标识=0x44535043#'DSPC'，用来认领本后端建的库
忙等毫秒=5000#锁住时的等待上限。协议常量，不是部署配置

建表语句=(
    'CREATE TABLE segments ('
    ' segment_uuid TEXT PRIMARY KEY,'
    ' parent_segment_uuid TEXT REFERENCES segments(segment_uuid),'
    ' parent_end_seq INTEGER,'
    ' base_seq INTEGER NOT NULL CHECK(base_seq >= 0))',
    'CREATE TABLE traces ('
    ' trace_uuid TEXT PRIMARY KEY,'
    ' header TEXT NOT NULL,'
    ' tail_segment_uuid TEXT NOT NULL REFERENCES segments(segment_uuid),'
    ' inherited_count INTEGER NOT NULL CHECK(inherited_count >= 0))',
    'CREATE UNIQUE INDEX exclusive_trace_head ON traces(tail_segment_uuid)',
    'CREATE TABLE frames ('
    ' segment_uuid TEXT NOT NULL REFERENCES segments(segment_uuid),'
    ' start_seq INTEGER NOT NULL CHECK(start_seq >= 0),'
    ' end_seq INTEGER NOT NULL CHECK(end_seq > start_seq),'
    f' {帧codec约束},'
    ' payload BLOB NOT NULL,'
    ' PRIMARY KEY(segment_uuid, start_seq))',
    'CREATE TABLE segment_ancestors ('
    ' segment_uuid TEXT NOT NULL REFERENCES segments(segment_uuid),'
    ' ancestor_uuid TEXT NOT NULL REFERENCES segments(segment_uuid),'
    ' end_seq INTEGER NOT NULL CHECK(end_seq >= 0),'
    ' PRIMARY KEY(segment_uuid, ancestor_uuid),'
    ' CHECK(segment_uuid != ancestor_uuid))',
)#建表。段是不可变的，祖先区间随段插入在同一次事务里落表

# 三条查询都以「该段最后一帧的 end_seq」充当段内条数；COALESCE 的 0 用于空段
段条数子查询='''COALESCE((SELECT end_seq FROM frames WHERE segment_uuid = s.segment_uuid
    ORDER BY start_seq DESC LIMIT 1), 0)'''

元数据查询=f'''SELECT t.trace_uuid, header, tail_segment_uuid, inherited_count, base_seq,
  base_seq + {段条数子查询} AS event_count
  FROM traces t LEFT JOIN segments s ON s.segment_uuid = t.tail_segment_uuid'''

段查询=f'''SELECT s.*, {段条数子查询} AS event_count FROM segments s WHERE segment_uuid = ?'''

祖先查询=f'''SELECT s.*, a.end_seq AS visible_end, {段条数子查询} AS event_count
  FROM segment_ancestors a JOIN segments s ON s.segment_uuid = a.ancestor_uuid
  WHERE a.segment_uuid = ? AND s.base_seq <= ?
  ORDER BY s.base_seq DESC, a.end_seq DESC LIMIT 1'''


@数据类(frozen=True)
class 会话元数据:
    '一条会话在段链上的位置：尾段、继承条数与当前逻辑条数'
    标识:str
    头文本:str
    尾段号:str
    继承条数:int
    基序号:int
    逻辑条数:int

    @staticmethod
    def 从(行:object)->会话元数据:
        'SQL 行转记录。列名固定，缺列说明 schema 与代码不同步'
        return 会话元数据(行['trace_uuid'],行['header'],行['tail_segment_uuid'],行['inherited_count'],行['base_seq'],行['event_count'])


@数据类(frozen=True)
class 段信息:
    '一个段的物理事实：父段、基序号与段内条数'
    段号:str
    父段号:object
    父段条数:object
    基序号:int
    段条数:int

    @staticmethod
    def 从(行:object)->段信息:
        'SQL 行转记录'
        return 段信息(行['segment_uuid'],行['parent_segment_uuid'],行['parent_end_seq'],行['base_seq'],行['event_count'])


@数据类(frozen=True)
class 祖先段:
    '覆盖某偏移的祖先段，带上它在这个偏移上可见到哪一条'
    段信息:段信息
    可见终点:int

    @staticmethod
    def 从(行:object)->祖先段:
        'SQL 行转记录'
        return 祖先段(段信息.从(行),行['visible_end'])


@数据类(frozen=True)
class 帧行:
    '库里的一帧：起始序号、终点序号、存储编码与载荷'
    起始序号:int
    终点序号:int
    存储编码:int
    载荷:bytes

    @staticmethod
    def 从(行:object)->帧行:
        'SQL 行转记录'
        return 帧行(行['start_seq'],行['end_seq'],行['codec'],行['payload'])


class 数据库:
    '一个已打开的库。schema 版本与应用的认领在这里核，绝不自作主张重建'

    def __init__(自身,路径:str):
        '打开连接并核对 schema。库不存在就建'
        自身.路径=路径
        自身._锁=threading.RLock()
        自身._连接=sqlite3.connect(路径,timeout=忙等毫秒/1000,check_same_thread=False)
        自身._连接.row_factory=sqlite3.Row
        自身._连接.execute('PRAGMA foreign_keys = ON')
        自身._连接.execute('PRAGMA synchronous = FULL')
        自身._连接.execute('PRAGMA journal_mode = WAL')
        try:
            自身._核对架构()
        except BaseException:
            自身._连接.close()
            raise

    def _核对架构(自身):
        '新库建表；已有库必须是本后端建的且版本匹配'
        版本=自身._连接.execute('PRAGMA user_version').fetchone()[0]
        标识=自身._连接.execute('PRAGMA application_id').fetchone()[0]
        if 版本==0 and 标识==0:
            表=自身._连接.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
            if len(表)>0:
                raise 持久化错误('session-persistence-sqlite: 拒绝一个不属于本后端的 SQLite 数据库')
            自身._建表()
            return
        if 版本!=数据库格式版本 or 标识!=应用标识:
            raise 持久化错误('session-persistence-sqlite: 不支持的数据库 schema，库保持原样')

    def _建表(自身):
        '建表、装祖先区间触发器，最后写认领标识'
        with 自身._事务():
            for 语句 in 建表语句:
                自身._连接.execute(语句)
            # 祖先区间随新段插入，在同一次事务里落表，因此读取端永不看到半棵祖先链
            自身._连接.execute(
                'CREATE TRIGGER segments_index_ancestors AFTER INSERT ON segments'
                ' WHEN NEW.parent_segment_uuid IS NOT NULL BEGIN'
                ' INSERT INTO segment_ancestors VALUES (NEW.segment_uuid, NEW.parent_segment_uuid, NEW.parent_end_seq);'
                ' INSERT INTO segment_ancestors SELECT NEW.segment_uuid, ancestor_uuid, end_seq'
                ' FROM segment_ancestors WHERE segment_uuid = NEW.parent_segment_uuid; END')
            自身._连接.execute(f'PRAGMA application_id = {应用标识}')
            自身._连接.execute(f'PRAGMA user_version = {数据库格式版本}')

    def _事务(自身)->_事务上下文:
        '一段显式事务。提交失败时状态未知，连接随即作废'
        return _事务上下文(自身)

    def 关闭(自身):
        '关掉连接'
        with 自身._锁:
            自身._连接.close()

    def 查询元数据(自身,标识:str)->会话元数据|None:
        '取一条会话的元数据'
        with 自身._锁:
            行=自身._连接.execute(元数据查询+' WHERE t.trace_uuid = ?',(标识,)).fetchone()
        return None if 行 is None else 会话元数据.从(行)

    def 列举元数据(自身)->list:
        '取全部会话的元数据'
        with 自身._锁:
            return [会话元数据.从(行) for 行 in 自身._连接.execute(元数据查询+' ORDER BY t.trace_uuid')]

    def 查询段(自身,段号:str)->段信息:
        '取一个段'
        with 自身._锁:
            行=自身._连接.execute(段查询,(段号,)).fetchone()
        if 行 is None:
            raise 持久化错误('session-persistence-sqlite: 段链引用了不存在的段')
        return 段信息.从(行)

    def 查询祖先(自身,段号:str,偏移:int)->祖先段|None:
        '取覆盖该偏移的最近祖先段'
        with 自身._锁:
            行=自身._连接.execute(祖先查询,(段号,偏移)).fetchone()
        return None if 行 is None else 祖先段.从(行)

    def 读帧(自身,段号:str,起:int,止:int)->list:
        '取与某个区间重叠的帧，按起始序号排序'
        with 自身._锁:
            return [帧行.从(行) for 行 in 自身._连接.execute(
                'SELECT start_seq, end_seq, codec, payload FROM frames'
                ' WHERE segment_uuid = ? AND end_seq > ? AND start_seq < ? ORDER BY start_seq',
                (段号,起,止))]

    def 写会话(自身,标识:str,头文本:str,头段号:str,继承条数:int,帧列表:list):
        '在一个事务里写会话头、根段与全部帧'
        with 自身._锁,自身._事务():
            自身._连接.execute('INSERT INTO segments VALUES (?, NULL, NULL, 0)',(头段号,))
            自身._连接.execute('INSERT INTO traces VALUES (?, ?, ?, ?)',(标识,头文本,头段号,继承条数))
            自身._写帧(头段号,0,帧列表)

    def 写分叉(自身,标识:str,头文本:str,父标识:str,父条数:int,切点段号:str,切点条数:int,继承条数:int,帧列表:list):
        '共享父前缀，并在同一次事务里写子会话'
        with 自身._锁,自身._事务():
            父=自身._连接.execute(元数据查询+' WHERE t.trace_uuid = ?',(父标识,)).fetchone()
            if 父 is None:
                raise 会话持久化未找到错误(父标识)
            父记录=会话元数据.从(父)
            if 父条数>父记录.逻辑条数:
                raise 持久化错误(f'父会话 {父标识!r} 没有持久化到 {父条数} 条事件')
            新段号=str(uuid.uuid4())
            自身._连接.execute('INSERT INTO segments VALUES (?, ?, ?, ?)',
                (新段号,切点段号,切点条数,父记录.基序号+切点条数))
            自身._连接.execute('INSERT INTO traces VALUES (?, ?, ?, ?)',(标识,头文本,新段号,继承条数))
            自身._写帧(新段号,0,帧列表)

    def 追加帧(自身,段号:str,起始:int,帧列表:list):
        '在既有段末尾追加帧'
        with 自身._锁,自身._事务():
            自身._写帧(段号,起始,帧列表)

    def 写段尾(自身,标识:str,条数:int)->str:
        '新开一个段承接后续追加，并把会话的尾指向它'
        with 自身._锁,自身._事务():
            行=自身._连接.execute(元数据查询+' WHERE t.trace_uuid = ?',(标识,)).fetchone()
            if 行 is None:
                raise 会话持久化未找到错误(标识)
            元=会话元数据.从(行)
            新段号=str(uuid.uuid4())
            自身._连接.execute('INSERT INTO segments VALUES (?, ?, ?, ?)',
                (新段号,元.尾段号,条数,元.基序号+条数))
            自身._连接.execute('UPDATE traces SET tail_segment_uuid = ? WHERE trace_uuid = ?',(新段号,标识))
        return 新段号

    def _写帧(自身,段号:str,起始:int,帧列表:list):
        '按顺序插入帧，末帧的终点即段的条数'
        序号=起始
        for 帧 in 帧列表:
            自身._连接.execute(
                'INSERT INTO frames (segment_uuid, start_seq, end_seq, codec, payload) VALUES (?, ?, ?, ?, ?)',
                (段号,序号,序号+帧.条数,帧.存储编码,帧.字节))
            序号+=帧.条数

    def 是否存在(自身,标识:str)->bool:
        '该会话是否有行'
        with 自身._锁:
            return 自身._连接.execute('SELECT 1 FROM traces WHERE trace_uuid = ?',(标识,)).fetchone() is not None


class _事务上下文:
    '显式事务的上下文。回滚失败时把连接标记为不可用'
    def __init__(自身,库:数据库):
        自身.库=库

    def __enter__(自身)->object:
        '开事务'
        自身.库._连接.execute('BEGIN IMMEDIATE')
        return 自身.库._连接

    def __exit__(自身,类型:object,值:object,回溯:object)->bool:
        '成功提交，失败回滚'
        if 类型 is None:
            自身.库._连接.execute('COMMIT')
            return False
        try:
            自身.库._连接.execute('ROLLBACK')
        except sqlite3.Error:
            pass
        return False


class sqlite存储:
    '一套段链读写。句柄不记游标，游标由协调器唯一持有'

    def __init__(自身,数据库路径:str,每帧事件数:int,压缩方式:str):
        '记下路径与帧参数，库在首次使用时打开'
        自身.路径=数据库路径
        自身.每帧事件数=每帧事件数
        自身.压缩方式=压缩方式
        自身._库=None
        自身._打开锁=threading.Lock()

    def 库(自身)->数据库:
        '惰性打开库'
        if 自身._库 is not None:
            return 自身._库
        with 自身._打开锁:
            if 自身._库 is None:
                目录=os.path.dirname(自身.路径)
                if 目录!='':
                    os.makedirs(目录,exist_ok=True)
                自身._库=数据库(自身.路径)
        return 自身._库

    def 关闭(自身):
        '关掉库'
        with 自身._打开锁:
            if 自身._库 is not None:
                自身._库.关闭()
                自身._库=None

    def 编码批次(自身,事件列表:list)->list:
        '把一批事件切成若干帧。每帧自带 codec，写入后不再变'
        帧列表=[]
        for 起 in range(0,len(事件列表),自身.每帧事件数):
            片段=事件列表[起:起+自身.每帧事件数]
            行列表=[json.dumps(事件,ensure_ascii=False,separators=(',',':'),sort_keys=True) for 事件 in 片段]
            帧列表.append(编码帧(行列表,自身.压缩方式))
        return 帧列表

    def 创建(自身,标识:str,头文本:str,继承条数:int,帧列表:list):
        '写一条全新会话。已存在则拒绝'
        库=自身.库()
        if 库.是否存在(标识):
            raise 会话已存在错误(标识)
        库.写会话(标识,头文本,str(uuid.uuid4()),继承条数,帧列表)

    def 读取(自身,标识:str,偏移:int,长度:int|None)->list:
        '读一段连续逻辑事件。段链与帧按索引取，不整库扫'
        库=自身.库()
        元=库.查询元数据(标识)
        if 元 is None:
            raise 会话持久化未找到错误(标识)
        止=元.逻辑条数 if 长度 is None else 偏移+min(长度,max(0,元.逻辑条数-偏移))
        区间列表=自身._段链区间(库,元,偏移)
        行文本=[]
        for 段,段终点 in reversed(区间列表):
            起=max(0,偏移-段.基序号)
            尽=min(段终点,止-段.基序号)
            if 尽<=起:
                continue
            行文本.extend(自身._读段区间(库,标识,段.段号,起,尽))
        事件列表=[]
        for 下标,文本 in enumerate(行文本):
            try:
                原始=json.loads(文本)
            except json.JSONDecodeError as 错误:
                raise 会话持久化损坏错误(
                    f'会话 {标识!r} 第 {偏移+下标} 条事件的字节无法解析',错误) from 错误
            事件列表.append(解码事件(原始,标识,偏移+下标))
        return 事件列表

    @staticmethod
    def _段链区间(库:数据库,元:会话元数据,偏移:int)->list:
        '从尾段沿祖先链向根走，收集与 [偏移, 尾) 相交的段以及它在偏移上的可见终点'
        区间列表=[]
        当前=库.查询段(元.尾段号)
        终点=元.逻辑条数-当前.基序号
        已访问=set()
        while True:
            if 当前.段号 in 已访问:
                raise 持久化错误('session-persistence-sqlite: 段链成环')
            已访问.add(当前.段号)
            if 终点<0 or 终点>当前.段条数:
                raise 持久化错误('session-persistence-sqlite: 段链的终点不合法')
            区间列表.append((当前,终点))
            if 当前.父段号 is None or 当前.基序号<=偏移:
                return 区间列表
            上=库.查询祖先(当前.段号,偏移)
            if 上 is None:
                raise 持久化错误('session-persistence-sqlite: 找不到覆盖该偏移的祖先段')
            当前=上.段信息
            终点=上.可见终点

    @staticmethod
    def _读段区间(库:数据库,标识:str,段号:str,起:int,尽:int)->list:
        '把一个段内 [起,尽) 的帧拼成行文本。中间断档即段损坏'
        行文本=[]
        预期=起
        for 帧 in 库.读帧(段号,起,尽):
            帧文本=解码帧(帧.存储编码,帧.载荷)
            if 帧.起始序号>预期:
                break
            终=min(尽,帧.终点序号)
            行文本.extend(帧文本[预期-帧.起始序号:终-帧.起始序号])
            预期=终
        if 预期!=尽:
            raise 持久化错误(f'session-persistence-sqlite: 会话 {标识!r} 的段 {段号!r} 不完整')
        return 行文本

    def 载入(自身,标识:str)->dict|None:
        '读一条完整会话：头、继承条数、事件。协调器再做校验与收养'
        库=自身.库()
        元=库.查询元数据(标识)
        if 元 is None:
            return None
        头=自身._解元头(元,标识)
        事件列表=自身.读取(标识,0,None)
        return {
            'meta':头,
            'inheritedEventCount':元.继承条数,
            'events':事件列表,
            'eventState':'detached',
            'revision':sqlite存储工具.修订单(元),
            'status':'current',
        }

    def _解元头(自身,元:会话元数据,标识:str)->dict:
        '把库里存的头文本还原成会话头，并核身份与版本'
        try:
            头对象=json.loads(元.头文本)
        except json.JSONDecodeError as 错误:
            raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头不是合法 JSON',错误) from 错误
        头=sqlite编解码工具.解码头(头对象,标识)
        存储契约工具.断言已存标识(标识,头)
        存储契约工具.断言版本(头,{'kind':'sqlite','path':自身.路径})
        return 头

    def 观察(自身,标识:str)->会话快照类型|None:
        '只看元数据，不读事件'
        元=自身.库().查询元数据(标识)
        if 元 is None:
            return None
        return 会话快照(自身._解元头(元,标识),sqlite存储工具.修订单(元),'current',带格式状态=True)

    def 列举(自身)->list:
        '列出全部会话快照'
        结果=[]
        for 元 in 自身.库().列举元数据():
            try:
                头=自身._解元头(元,元.标识)
            except (会话持久化损坏错误,会话格式不支持错误):
                continue#坏头跳过，直接打开仍会报错
            结果.append(会话快照(头,sqlite存储工具.修订单(元),'current',带格式状态=True))
        return 结果

    def 修订(自身,标识:str)->str|None:
        '取一条会话的修订串'
        元=自身.库().查询元数据(标识)
        return None if 元 is None else sqlite存储工具.修订单(元)

    def 追加(自身,标识:str,会话头:dict,事件列表:list,已物化:bool,继承事件数:int):
        '追加一批。未物化时若库里没有日志就是创建'
        if len(事件列表)==0 and 已物化:
            return
        库=自身.库()
        帧列表=自身.编码批次(事件列表)
        if not 已物化:
            库.写会话(标识,建头文本(会话头),str(uuid.uuid4()),继承事件数,帧列表)
            return
        元=库.查询元数据(标识)
        if 元 is None:
            raise 会话持久化未找到错误(标识)
        库.追加帧(元.尾段号,元.逻辑条数-元.基序号,帧列表)


class sqlite存储工具:
    '围绕 SQLite 会话修订串的操作'

    @staticmethod
    def 修订单(元:会话元数据)->str:
        '一条会话的修订串：尾段加逻辑条数，任一项变都算语料变了'
        return f'{元.尾段号}:{元.逻辑条数}'
