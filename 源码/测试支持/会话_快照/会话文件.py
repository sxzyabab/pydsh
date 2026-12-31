from __future__ import annotations
lazy import json,os,re
lazy from dataclasses import dataclass as 数据类
lazy from ...会话.会话格式 import 会话格式文件名工具
lazy from .异常 import 会话快照错误

__all__=[#仅中文公开名
    '会话夹具文件名','写入器快照名','解析会话夹具名','会话夹具文件列表','会话夹具名列表',
    '会话头版本','断言会话夹具版本','持久会话文件名','解析持久会话文件名',
    '最新持久会话路径','断言持久会话版本',
]

夹具文件模式=re.compile(r'^session(?:\.([1-9]\d*))?(?:\.v([1-9]\d*))?\.jsonl$')

@数据类(frozen=True)
class 夹具名:
    '一份规范会话夹具文件名拆开的序号、世代和原名'
    索引:int
    版本:int
    名称:str

@数据类(frozen=True)
class 持久名:
    '一份持久化基名拆开的世代、压缩和原名'
    版本:object
    压缩:str
    名称:str

@数据类(frozen=True)
class 持久挑选:
    '一个目录里目前选中的最高世代路径'
    路径:str
    版本:object

def 会话夹具文件名(索引:int,版本:int)->str:
    '返回一份父/序与世代的规范夹具文件名'
    if isinstance(索引,bool) or not isinstance(索引,int) or 索引<0:
        raise 会话快照错误('session fixture index 必须是非负整数')
    if isinstance(版本,bool) or not isinstance(版本,int) or 版本<0:
        raise 会话快照错误('Session format version 必须是非负整数')
    序段='' if 索引==0 else f'.{索引}'
    世代段='' if 版本==0 else f'.v{版本}'
    return f'session{序段}{世代段}.jsonl'

def 写入器快照名(索引:int)->str:
    '为保留的历史回放角色命名原生写者预言'
    if isinstance(索引,bool) or not isinstance(索引,int) or 索引<0:
        raise 会话快照错误('writer snapshot index 必须是非负整数')
    return f"writer{'' if 索引==0 else f'.{索引}'}.expected.jsonl"

def 解析会话夹具名(名称:str)->夹具名|None:
    '解析一份规范录制会话夹具文件名'
    匹配=夹具文件模式.match(名称)
    if 匹配 is None:
        if 名称.startswith('session') and 名称.endswith('.jsonl'):#像夹具但非法
            raise 会话快照错误(f'非法的会话夹具名：{名称}')
        return None
    索引=0 if 匹配.group(1) is None else int(匹配.group(1))
    版本=0 if 匹配.group(2) is None else int(匹配.group(2))
    return 夹具名(索引,版本,名称)

def 会话夹具文件列表(名称列表:list)->list:
    '为每个父/序夹具角色选出最高世代'
    已选={}
    身份集=set()
    for 名称 in 名称列表:
        夹具=解析会话夹具名(名称)
        if 夹具 is None:
            continue
        身份=f"{夹具.索引}/{夹具.版本}"
        if 身份 in 身份集:
            raise 会话快照错误(f'会话夹具世代重复：{名称}')
        身份集.add(身份)
        先前=已选.get(夹具.索引)
        if 先前 is None or 夹具.版本>先前.版本:
            已选[夹具.索引]=夹具
    if 0 not in 已选:
        raise 会话快照错误('缺少父会话夹具')
    有序=sorted(已选.values(),key=lambda 项:项.索引)
    for 偏移,夹具 in enumerate(有序):
        if 夹具.索引!=偏移:
            raise 会话快照错误(f"会话夹具角色必须连续：期望索引 {偏移}，实际是 {夹具.名称}")
    return 有序

def 会话夹具名列表(名称列表:list)->list:
    '校验并排序情景目录已选 Session 夹具文件名'
    return [项.名称 for 项 in 会话夹具文件列表(名称列表)]

def 会话头版本(内容:str,标签:str)->int:
    '从一份 Session JSONL 头读取声明的物理世代'
    行=next((候选 for 候选 in 内容.splitlines() if 候选.strip()!=''),None)
    if 行 is None:
        raise 会话快照错误(f'{标签}：会话夹具是空的')
    try:
        值=json.loads(行)
    except json.JSONDecodeError as 错误:
        raise 会话快照错误(f'{标签}: 会话头不是合法 JSON') from 错误
    if not isinstance(值,dict) or 值.get('type')!='session':
        raise 会话快照错误(f'{标签}：第一条记录必须是 Session 头')
    版本=值.get('version')
    if not isinstance(版本,int) or isinstance(版本,bool) or 版本<0:
        raise 会话快照错误(f'{标签}：Session 头的 version 必须是非负整数')
    return 版本

def 断言会话夹具版本(名称:str,内容:str)->int:
    '要求夹具规范文件名世代等于其头声明'
    夹具=解析会话夹具名(名称)
    if 夹具 is None:
        raise 会话快照错误(f'不是会话夹具名：{名称}')
    首行=next((候选 for 候选 in 内容.splitlines() if 候选.strip()!=''),None)
    if 首行 is not None:
        try:
            投影=json.loads(首行)
        except json.JSONDecodeError:
            投影=None
        if isinstance(投影,dict) and 投影.get('type')=='session' and 'version' not in 投影:
            if 夹具.版本!=0:
                raise 会话快照错误(f'{名称}：没有 version 的投影 Session 头属于格式 v0')
            return 0
    头版本=会话头版本(内容,名称)
    if 头版本!=夹具.版本:
        raise 会话快照错误(
            f"{名称}：文件名声明 Session 格式 v{夹具.版本}，头声明 v{头版本}",
        )
    return 头版本

def 持久会话文件名(版本:object,压缩:str='raw')->str:
    '返回一份世代与压缩的规范持久化基名'
    return f"{会话格式文件名工具.会话格式日志文件名(版本)}{'.zstd' if 压缩=='zstd' else ''}"

def 解析持久会话文件名(名称:str)->持久名|None:
    '从 Session 自有目录解析规范持久化基名'
    压缩='zstd' if 名称.endswith('.zstd') else 'raw'
    基名=名称[:-len('.zstd')] if 压缩=='zstd' else 名称
    版本=会话格式文件名工具.解析会话格式日志文件名(基名)
    if 版本 is None:
        return None
    return 持久名(版本,压缩,名称)

def 最新持久会话路径(路径列表:list,压缩:str='raw')->list:
    '为每个物理 Session 目录选一条最高世代持久化路径'
    已选={}
    for 路径 in 路径列表:
        解析=解析持久会话文件名(os.path.basename(路径))
        if 解析 is None or 解析.压缩!=压缩:
            continue
        目录=os.path.dirname(路径)
        先前=已选.get(目录)
        if 先前 is None or 解析.版本>先前.版本:
            已选[目录]=持久挑选(路径,解析.版本)
    return sorted(项.路径 for 项 in 已选.values())

def 断言持久会话版本(名称:str,内容:str)->int:
    '要求持久化基名世代等于其 Session 头'
    持久=解析持久会话文件名(名称)
    if 持久 is None:
        raise 会话快照错误(f'不是规范的 Session 持久化文件名：{名称}')
    头版本=会话头版本(内容,名称)
    if 头版本!=持久.版本:
        raise 会话快照错误(
            f"{名称}：文件名声明 Session 格式 v{持久.版本}，头声明 v{头版本}",
        )
    return 头版本
