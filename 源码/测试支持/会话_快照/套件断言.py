'快照套件的断言、常量与场景表工具'
from __future__ import annotations
lazy import json,os,re
lazy from .清单 import 解析快照清单
lazy from .会话文件 import 会话夹具名列表
lazy from .异常 import 会话快照错误

__all__=[
    '系统提示词快照','工具模式快照','视窗标准输出快照','工具令牌','打包块行类型',
    '子工具模式快照','子系统提示词快照','断言相等','断言真','断言大于',
    '读取文本','写入文本','场景是否跳过','标准输出期望变体','主张共享快照',
    '断言唯一快照内容','会话夹具名','列出会话夹具','夹具上下文',
]

系统提示词快照='system-prompt.expected.md'
工具模式快照='tool-schemas.expected.json'
视窗标准输出快照='stdout.expected.windows.jsonl'
工具令牌='{{tools}}'
打包块行类型=frozenset(['text-chunks','reasoning-chunks','tool-call-chunks'])
UUID模式=re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z',re.I|re.ASCII)

def 子工具模式快照(索引:int)->str:
    '返回某一子 fixture 索引的专用工具 schema sidecar'
    return f'tool-schemas.{索引}.expected.json'

def 子系统提示词快照(索引:int)->str:
    '返回某一子 fixture 索引的专用系统提示词 sidecar'
    return f'system-prompt.{索引}.expected.md'

def 断言相等(实际:object,期望:object,消息:str=''):
    'vitest expect().toEqual / toBe 替代'
    if 实际!=期望:
        raise 会话快照错误(消息 or f'{实际!r} != {期望!r}')

def 断言真(条件:object,消息:str=''):
    'vitest expect().toBe(true) 替代'
    if not 条件:
        raise 会话快照错误(消息 or 'expected true')

def 断言大于(实际:object,下限:object,消息:str=''):
    'vitest expect().toBeGreaterThan 替代'
    if not (实际>下限):
        raise 会话快照错误(消息 or f'{实际!r} !> {下限!r}')

def 读取文本(路径:str)->str:
    '读取整个文本文件'
    with open(路径,'r',encoding='utf-8') as 句柄:
        return 句柄.read()

def 写入文本(路径:str,内容:str):
    '写入整个文本文件'
    with open(路径,'w',encoding='utf-8',newline='\n') as 句柄:
        句柄.write(内容)

def 场景是否跳过(场景:dict,录制中:object,平台:str|None=None,有Pwsh:object=None)->bool:
    '本模式与宿主下场景运行测试是否跳过'
    if 平台 is None:
        平台='win32' if os.name=='nt' else 'posix'
    if 录制中 and not 场景.get('recorded'):
        return True
    if 场景.get('posixOnly') is True and 平台=='win32':
        return True
    return 场景.get('pwshOnly') is True and 有Pwsh is not True

def 标准输出期望变体(场景:dict,平台:str|None=None)->list:
    '选择共享 stdout 期望输出加上场景声明的任何平台原生断言'
    if 平台 is None:
        平台='win32' if os.name=='nt' else 'posix'
    规范={'file':'stdout.expected.jsonl','cwdPathMode':'canonical'}
    if 平台!='win32' or 场景.get('pinsNativeWindowsStdout') is not True:
        return [规范]
    return [规范,{'file':视窗标准输出快照,'cwdPathMode':'native'}]

def 主张共享快照(主张表:dict,源:object,场景:object,内容:object):
    '记录一个场景对共享快照源生成的内容'
    先前=主张表.get(源)
    if 先前 is not None and 先前['content']!=内容:
        raise 会话快照错误(f"acp-snapshot: shared snapshot {源} diverged between {先前['scenario']} and {场景}")
    if 先前 is None:
        主张表[源]={'scenario':场景,'content':内容}

def 断言唯一快照内容(种类:str,快照列表:list):
    '拒绝不同路径下字节相同的已提交快照'
    首路径={}
    for 快照 in 快照列表:
        先前=首路径.get(快照['content'])
        if 先前 is not None:
            raise 会话快照错误(f"acp-snapshot: identical {种类} snapshots appear in {先前} and {快照['path']}; reuse one source")
        首路径[快照['content']]=快照['path']

def 会话夹具名(名称列表:list)->list:
    '校验并排序场景目录的会话 fixture 文件名（每角色取最高世代）'
    return 会话夹具名列表(名称列表)

def 列出会话夹具(目录:str)->list:
    '读取一个场景目录已校验的会话 fixture 清单'
    名称=[名 for 名 in os.listdir(目录) if os.path.isfile(os.path.join(目录,名))]
    return 会话夹具名(名称)

def 夹具上下文(夹具:str)->dict:
    '从 fixture 自有会话头推导归一化值'
    首行=next((行 for 行 in 夹具.split('\n') if 行.strip()!=''),'{}')
    头=json.loads(首行)
    return {
        'sessionIds':[头['id']] if isinstance(头.get('id'),str) else [],
        'cwd':头['cwd'] if isinstance(头.get('cwd'),str) else '\0no-cwd\0',
    }
