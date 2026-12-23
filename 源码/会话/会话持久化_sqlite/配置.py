'SQLite 会话持久化：事件按段存进一个数据库，读写全部走标准库 sqlite3'
from __future__ import annotations
import os
import sqlite3
import threading
from dataclasses import dataclass as 数据类
from ...内核.会话 import 会话格式版本
from ..会话持久化 import (
    持久化错误,
    会话持久化未找到错误,
    会话已存在错误,
    会话格式不支持错误,
    会话持久化损坏错误,
)
from ..会话持久化 import 会话持久化,默认冷读缓存容量,默认写批最大延迟毫秒,持久化协调器,写批延迟上限毫秒
from ..会话持久化_jsonl import 租约文件名,会话写租约
from ..会话持久化_jsonl import 会话已有写主错误
from ..会话持久化_jsonl import 产物路径工具

__all__=['包名','配置','sqlite持久化配置','数据库格式版本']

包名='@deepseek-ai/dsh-session-persistence-sqlite'

数据库格式版本=1#本后端私有 schema 版本。不兼容既不迁移也不重置，直接拒绝
应用标识=0x44535043#'DSPC'，用来认领本后端建的库
忙等毫秒=5000#锁住时的等待上限。协议常量，不是部署配置
默认每帧事件数=64#一帧的事件数。帧是压缩与解码的单位，写入后不再变
帧存储纯文本=0#未压缩帧的 codec 值
帧存储zstd=1#zstd 帧的 codec 值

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
    ' codec INTEGER NOT NULL CHECK(codec IN (0, 1)),'
    ' payload BLOB NOT NULL,'
    ' PRIMARY KEY(segment_uuid, start_seq))',
    'CREATE TABLE segment_ancestors ('
    ' segment_uuid TEXT NOT NULL REFERENCES segments(segment_uuid),'
    ' ancestor_uuid TEXT NOT NULL REFERENCES segments(segment_uuid),'
    ' end_seq INTEGER NOT NULL CHECK(end_seq >= 0),'
    ' PRIMARY KEY(segment_uuid, ancestor_uuid),'
    ' CHECK(segment_uuid != ancestor_uuid))',
)#建表。段是不可变的，祖先区间随段插入在同一次事务里落表


@数据类
class sqlite持久化配置:
    '数据库放哪，旧 JSONL 目录在哪，帧多大，冷读缓存多大，写批最多等多久'
    数据库路径:str
    旧根:str
    每帧事件数:int
    冷读容量:int
    写批延迟:int


class sqlite持久化配置模式:
    '数据库路径必填。旧根用于读老会话，缺省与数据库同目录'
    def 校验数据(自身,数据:dict|None=None)->sqlite持久化配置:
        '缺数据库路径就拒绝加载。后面的协调器不再核同一组数'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise 持久化错误('session-persistence-sqlite: 配置必须是对象')
        if 'path' not in 数据:
            raise 持久化错误('session-persistence-sqlite: path 必填')
        路径=数据['path']
        if type(路径) is not str or 路径.strip()=='':
            raise 持久化错误('session-persistence-sqlite: path 必填')
        旧根=None
        if 'legacyRoot' in 数据:
            旧根=数据['legacyRoot']
        if 旧根 is None:
            旧根=os.path.dirname(os.path.abspath(路径))
        if type(旧根) is not str or 旧根.strip()=='':
            raise 持久化错误('session-persistence-sqlite: legacyRoot 必须是字符串')
        每帧=默认每帧事件数
        if 'frameEvents' in 数据:
            每帧=数据['frameEvents']
        if isinstance(每帧,bool) or type(每帧) is not int or 每帧<1:
            raise 持久化错误('session-persistence-sqlite: frameEvents 必须是正整数')
        冷读容量=默认冷读缓存容量
        if 'preparedSessionCacheSize' in 数据 and 数据['preparedSessionCacheSize'] is not None:
            冷读容量=数据['preparedSessionCacheSize']
        if isinstance(冷读容量,bool) or type(冷读容量) is not int or 冷读容量<1:
            raise 持久化错误('session-persistence-sqlite: preparedSessionCacheSize 必须是正整数')
        延迟=默认写批最大延迟毫秒
        if 'writeBatchMaxDelayMs' in 数据 and 数据['writeBatchMaxDelayMs'] is not None:
            延迟=数据['writeBatchMaxDelayMs']
        if 延迟 is None:
            延迟=默认写批最大延迟毫秒
        if isinstance(延迟,bool) or type(延迟) is not int or 延迟<1 or 延迟>写批延迟上限毫秒:
            raise 持久化错误(f'session-persistence-sqlite: writeBatchMaxDelayMs 必须是 1 到 {写批延迟上限毫秒} 之间的整数')
        return sqlite持久化配置(os.path.abspath(路径),os.path.abspath(旧根),每帧,冷读容量,延迟)


配置=sqlite持久化配置模式()
