'磁盘上的 JSON 单元：整文件一份文档，或每个记录一份带版本戳的文档'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from ..存储 import 介质格式错误,版本不匹配错误
lazy from ..存储 import 单元快照
if 仅类型检查:
    from ..存储 import 键值单元描述符
__all__=['单元状态','序列化','解析','按记录文档工具','解析记录']

@数据类
class 单元状态:
    '整文件布局下内存是权威。从未写入与显式 null 同一形态'
    版本:int
    全局值:object
    记录映射:dict

    def 快照(自身)->单元快照:
        '拷贝出给调用方的快照，改返回值不会改这份状态'
        拷贝={}
        for 表名,记录 in 自身.记录映射.items():
            拷贝[表名]=dict(记录)
        return 单元快照(拷贝,自身.全局值)

def 序列化(名称:str,状态:单元状态)->str:
    '把整单元状态写成一份文档'
    表投影={}
    for 表名,记录 in 状态.记录映射.items():
        表投影[表名]=dict(记录)
    文档={
        'unit':{'name':名称,'version':状态.版本},
        'global':状态.全局值,
        'tables':表投影,
    }
    #磁盘格式就是这份 JSON，缩进给人读，NaN 不能写出去
    return json.dumps(文档,indent=2,ensure_ascii=False,allow_nan=False)+'\n'

def 解析(文本:str,描述符:键值单元描述符)->单元状态:
    '解析整文件。版本必须是当前版本或 compatibleVersions，否则整份拒绝'
    try:
        文档=json.loads(文本)
    except json.JSONDecodeError as 错误:
        raise 介质格式错误(f"单元 '{描述符.名称}' 的文件不是合法 JSON",原因=错误) from 错误
    if not isinstance(文档,dict):
        raise 介质格式错误(f"单元 '{描述符.名称}' 的文件不是 JSON 对象")
    #头必须是本单元的整数版本，否则整份拒绝
    单元头=文档['unit'] if 'unit' in 文档 else None
    头名=单元头['name'] if isinstance(单元头,dict) and 'name' in 单元头 else None
    头版本=单元头['version'] if isinstance(单元头,dict) and 'version' in 单元头 else None
    头是整数=isinstance(头版本,int) and not isinstance(头版本,bool)
    if not isinstance(单元头,dict) or 头名!=描述符.名称 or not 头是整数:
        raise 介质格式错误(f"单元 '{描述符.名称}' 缺少或不是本单元的头")
    版本=单元头['version']
    if 版本 not in 描述符.接受版本():
        raise 版本不匹配错误(
            f"单元 '{描述符.名称}' 的存盘版本 {版本} 不被版本 {描述符.版本} 接受",
        )
    #缺表当空表；表不是对象则整份拒绝
    磁盘表=文档['tables'] if 'tables' in 文档 else None
    if not isinstance(磁盘表,dict):
        raise 介质格式错误(f"单元 '{描述符.名称}' 的 tables 不是对象")
    内存表={}
    for 表名 in 描述符.表名:
        if 表名 not in 磁盘表:
            内存表[表名]={}
            continue
        记录=磁盘表[表名]
        if not isinstance(记录,dict):
            raise 介质格式错误(f"单元 '{描述符.名称}' 的表 '{表名}' 不是对象")
        内存表[表名]=dict(记录)
    全局值=文档['global'] if 'global' in 文档 else None
    return 单元状态(版本,全局值,内存表)

class 按记录文档工具:
    '把一条记录写成带版本戳的 JSON 文档'

    @staticmethod
    def 序列化记录(版本:int,值:object)->str:
        '一条按记录文档：版本戳加记录值'
        return json.dumps({'version':版本,'record':值},indent=2,ensure_ascii=False,allow_nan=False)+'\n'


def 解析记录(文本:str,版本表:tuple)->tuple:
    '解析一条按记录文档。返回 (是否本单元文档, 记录值)。外文档或版本不在接受范围内时第一项为 False，记录值可以是 None'
    try:
        文档=json.loads(文本)
    except json.JSONDecodeError:
        return False,None
    if not isinstance(文档,dict) or 'version' not in 文档 or 'record' not in 文档:
        return False,None
    戳是整数=isinstance(文档['version'],int) and not isinstance(文档['version'],bool)
    if not 戳是整数 or 文档['version'] not in 版本表:
        return False,None
    return True,文档['record']
