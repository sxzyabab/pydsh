'SQLite 会话持久化：事件按段存进一个数据库，读写全部走标准库 sqlite3'
from __future__ import annotations
import os
lazy import sqlite3#只在打开库时用
import threading
from dataclasses import dataclass as 数据类
from pydantic import BaseModel,ConfigDict,Field,field_validator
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

__all__=['包名','sqlite持久化配置','数据库格式版本']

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


class sqlite持久化配置(BaseModel):
    '数据库放哪，旧 JSONL 目录在哪，帧多大，冷读缓存多大，写批最多等多久'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    数据库路径:str=Field(alias='path',min_length=1,description='SQLite 库文件的绝对路径')
    旧根:str|None=Field(None,alias='legacyRoot',description='旧 JSONL 会话目录，省略与数据库同目录')
    每帧事件数:int=Field(默认每帧事件数,alias='frameEvents',ge=1,description='一帧存多少个事件')
    冷读容量:int=Field(默认冷读缓存容量,alias='preparedSessionCacheSize',ge=1,description='冷读会话缓存容量')
    写批延迟:int=Field(默认写批最大延迟毫秒,alias='writeBatchMaxDelayMs',ge=1,le=写批延迟上限毫秒,description='写批最多等多久')

    @field_validator('数据库路径')
    @classmethod
    def 核对路径(类,待验:str)->str:
        '空白路径会在建库时才失败，加载期就拒掉'
        if len(待验.strip())==0:
            raise ValueError('path 必填')
        return os.path.abspath(待验)

    @field_validator('旧根')
    @classmethod
    def 核对旧根(类,待验:str|None)->str|None:
        '旧根缺省与数据库同目录'
        if 待验 is None:
            return None
        if len(待验.strip())==0:
            raise ValueError('legacyRoot 必须是字符串')
        return os.path.abspath(待验)
