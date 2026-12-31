'线协议 JSON 结构的模式。校验后交出对象；线路键只留在校验入口'
from __future__ import annotations
lazy import re,uuid
lazy from dataclasses import dataclass as 数据类
lazy from typing import Annotated,Literal
lazy from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    ValidationError,
    field_validator,
    model_validator,
)
lazy from ...依赖.工具 import 二进制
lazy from .异常 import ssh错误
lazy from .协议 import ssh协议版本
__all__=[
    'ssh错误','进程标识','文本流标识','线模式工具',
    '信息模式','路径信息模式','政策模式','目录项模式','意图模式','编辑模式',
    '写结果模式','编辑结果模式','环境模式','启动模式','握手模式','流端点模式',
    '结局模式','前台模式','终端活动模式','信息可空模式','路径信息可空模式',
]

uuid形态=re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\Z',re.ASCII)
哈希形态=re.compile(r'^[0-9a-f]{64}\Z',re.ASCII)
base64形态=re.compile(r'^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?\Z',re.ASCII)

def 认哈希(待验:object)->str:
    '小写 SHA-256 十六进制'
    if not isinstance(待验,str) or 哈希形态.match(待验) is None:
        raise ValueError('需要 SHA-256 十六进制摘要')
    return 待验

def 认base64(待验:object)->str:
    '规范 base64 文本，且可解码'
    if not isinstance(待验,str) or base64形态.match(待验) is None:
        raise ValueError('需要 base64 尾部')
    二进制.从base64(待验)
    return 待验

def 错误摘要(错误:ValidationError)->str:
    '把校验失败收成一行，带字段路径'
    片段=[]
    for 项 in 错误.errors():
        位置='.'.join(str(段) for 段 in 项['loc'])
        片段.append(位置+': '+项['msg'])
    return '; '.join(片段)

def 进程标识(原始:str)->str:
    '承认辅助协议进程身份'
    return 原始

def 文本流标识(原始:str)->str:
    '承认辅助协议文本迭代器身份'
    return 原始

def 认非负数值(待验:object)->object:
    '尺寸可为空，给了就必须非负'
    if 待验 is not None and 待验<0:
        raise ValueError('需要非负大小')
    return 待验

def 认非负整数(待验:object)->int:
    '必须是非负整数，布尔不算'
    if not isinstance(待验,int) or isinstance(待验,bool) or 待验<0:
        raise ValueError('需要非负整数')
    return 待验

class 线模式工具:
    '线协议 JSON 的校验与模式入口'

    @staticmethod
    def 认uuid(待验:object)->str:
        'UUID 文本'
        if not isinstance(待验,str) or uuid形态.match(待验) is None:
            raise ValueError('需要 UUID')
        uuid.UUID(待验)#正则过了还要核版本和分组
        return 待验

    @staticmethod
    def 认绝对路径(待验:object)->str:
        '非空、以 / 起、不含空字节'
        if not isinstance(待验,str) or len(待验)==0 or not 待验.startswith('/') or '\0' in 待验:
            raise ValueError('需要绝对 POSIX 路径')
        return 待验

    @staticmethod
    def 解析(结构:object,待验:object)->线结构:
        '校验成结构，只交出调用方确实给了的字段'
        try:
            模型=结构.model_validate(待验)
        except ValidationError as 错误:
            raise ssh错误(错误摘要(错误)) from None
        if not isinstance(待验,dict):
            raise ssh错误('需要对象')
        return 模型

    @staticmethod
    def 远端路径(待验:object)->str:
        '非空、以 / 起、不含空字节'
        try:
            return 线模式工具.认绝对路径(待验)
        except ValueError:
            raise ssh错误('需要绝对 POSIX 路径') from None

    @staticmethod
    def 认uuid文本(待验:object)->str:
        'UUID 文本，不合法则抛 ssh错误'
        try:
            return 线模式工具.认uuid(待验)
        except ValueError:
            raise ssh错误('需要 UUID') from None

    @staticmethod
    def 进程标识模式(待验:object)->str:
        '解析进程 id'
        return 进程标识(线模式工具.认uuid文本(待验))

    @staticmethod
    def 文本流标识模式(待验:object)->str:
        '解析文本迭代器 id'
        return 文本流标识(线模式工具.认uuid文本(待验))

    @staticmethod
    def 目标模式(待验:object)->线目标:
        '文件系统目标'
        模型=线模式工具.解析(目标结构,待验)
        return 线目标(模型.targetKey,模型.displayPath)

    @staticmethod
    def 输出快照模式(待验:object)->线输出快照:
        '收集尾'
        模型=线模式工具.解析(输出快照结构,待验)
        return 线输出快照(模型.tail,模型.totalBytes)

    @staticmethod
    def 输出快照帧上限(最大字节:int)->int:
        '按收集预算封顶'
        return min(64*1024*1024,最大字节*2+1024)

    @staticmethod
    def 解析准备结果(待验:object)->线准备结果:
        '预留应答'
        模型=线模式工具.解析(准备结果结构,待验)
        流表={}
        for 流名,端点 in 模型.streams.items():
            流表[流名]=流端点模式(端点)
        return 线准备结果(模型.id,流表)

    @staticmethod
    def 完成模式(待验:object)->线完成:
        'process.done 应答'
        模型=线模式工具.解析(完成结构,待验)
        收集={}
        for 流名,快照 in 模型.collected.items():
            收集[流名]=线模式工具.输出快照模式(快照)
        return 线完成(线结局(模型.outcome.exitCode,模型.outcome.signal),模型.spills,收集)

    @staticmethod
    def 收流模式(值:object)->str|线收集模式|None:
        '字符串原样留下，对象收成收集模式'
        if 值 is None or isinstance(值,str):
            return 值
        if type(值) is not dict or 'maxBytes' not in 值:
            raise ssh错误('需要标准流处置')
        溢出=None
        if 'spill' in 值 and 值['spill'] is not None:
            if type(值['spill']) is not dict or 'maxBytes' not in 值['spill']:
                raise ssh错误('需要溢出上限')
            溢出=值['spill']['maxBytes']
        return 线收集模式(值['maxBytes'],溢出)

绝对路径=Annotated[str,AfterValidator(线模式工具.认绝对路径)]
摘要=Annotated[str,AfterValidator(认哈希)]
base64文本=Annotated[str,AfterValidator(认base64)]
uuid文本=Annotated[str,AfterValidator(线模式工具.认uuid)]
非负尺寸=Annotated[int|float|None,AfterValidator(认非负数值)]
非负整数=Annotated[int,AfterValidator(认非负整数)]

class 线结构(BaseModel):
    '线协议对象：额外字段一律拒绝，类型不做宽松转换'
    model_config=ConfigDict(extra='forbid',strict=True)#与上游 strict 对象同义

class 目标结构(线结构):
    '文件系统目标'
    targetKey:绝对路径#执行环境里的路径
    displayPath:str#给人看的写法

class 信息结构(线结构):
    'stat 元数据'
    version:str
    type:Literal['file','directory','other']#跟随链接之后的类型
    size:非负尺寸=None#目录可以缺

class 路径信息结构(线结构):
    'lstat 元数据，末段不跟随'
    version:str
    type:Literal['file','directory','symlink','other']#这里保留符号链接
    size:非负尺寸=None

class 政策结构(线结构):
    '文件效果政策'
    mode:Literal['read-only','workspace-write','danger-full-access']
    workspaceRoot:绝对路径
    additionalWritableRoots:list[绝对路径]|None=None
    sessionId:str|None=None

class 目录项结构(线结构):
    '目录子项'
    name:str
    type:Literal['file','directory','other']
    target:目标结构
    version:str|None=None
    size:非负尺寸=None

class 写结果结构(线结构):
    '写观察'
    operation:Literal['create','update']
    version:str
    before:str|None=None#新建时没有写前版本
    after:str

class 编辑结果结构(线结构):
    '编辑观察'
    version:str
    before:str
    after:str

class 意图结构(线结构):
    '写意图'
    kind:Literal['createIfAbsent','replaceIfVersion']
    version:str|None=None

    @model_validator(mode='after')
    def 核对版本(自身)->意图结构:
        '版本替换必须带 version，新建不得带'
        if 自身.kind=='replaceIfVersion' and 自身.version is None:
            raise ValueError('需要 version')
        if 自身.kind=='createIfAbsent' and 自身.version is not None:
            raise ValueError('意外的 version')
        return 自身

class 编辑结构(线结构):
    '字面量编辑'
    oldString:str
    newString:str
    replaceAll:bool

def 环境模式(待验:object)->dict:
    '字符串到字符串或空'
    if not isinstance(待验,dict):
        raise ssh错误('需要环境记录')
    for 字段名,字段内容 in 待验.items():
        if not isinstance(字段名,str) or (字段内容 is not None and not isinstance(字段内容,str)):
            raise ssh错误('需要环境字符串或 null')
    return 待验

class 启动结构(线结构):
    '普通或终端启动'
    argv:list|None=None
    cwd:str|None=None
    env:dict|None=None
    graceMs:int|None=None
    stdio:dict|None=None
    terminal:dict|None=None

class 结局结构(线结构):
    '退出事实；两个字段由上游各自给出，缺席即当作未知'
    exitCode:int|None=None
    signal:str|None=None

class 输出快照结构(线结构):
    '收集尾'
    tail:base64文本
    totalBytes:非负整数#这一路流的总量，不是尾的长度

class 完成结构(线结构):
    'process.done 应答'
    outcome:结局结构
    spills:dict
    collected:dict

class 前台结构(线结构):
    '终端前台观测'
    processGroupId:int
    inputWaiting:bool

class 终端活动结构(线结构):
    '命令解释器活动观测'
    state:Literal['idle','busy','unknown']
    revision:非负整数

class 握手结构(线结构):
    '连接握手'
    protocol:int
    hash:摘要
    kind:Literal['script','executable']
    platform:Literal['linux','darwin']
    interpreterVersion:str
    executable:绝对路径
    root:绝对路径
    workspace:绝对路径
    bootstrapHash:摘要|None=None

    @field_validator('protocol')
    @classmethod
    def 核对协议(类,待验:int)->int:
        '只认当前版本'
        if 待验!=ssh协议版本:
            raise ValueError('需要协议 '+str(ssh协议版本))
        return 待验

class 流端点结构(线结构):
    '流坐标'
    path:绝对路径
    capability:摘要

class 准备结果结构(线结构):
    '预留应答'
    id:uuid文本
    streams:dict

def 信息模式(待验:object)->线信息:
    'stat 元数据'
    模型=线模式工具.解析(信息结构,待验)
    return 线信息(模型.version,模型.type,模型.size)

def 路径信息模式(待验:object)->线信息:
    'lstat 元数据'
    模型=线模式工具.解析(路径信息结构,待验)
    return 线信息(模型.version,模型.type,模型.size)

def 信息可空模式(待验:object)->线信息|None:
    'stat 元数据，或空'
    if 待验 is None:
        return None
    return 信息模式(待验)

def 路径信息可空模式(待验:object)->线信息|None:
    'lstat 元数据，或空'
    if 待验 is None:
        return None
    return 路径信息模式(待验)

def 政策模式(待验:object)->线政策:
    '文件效果政策'
    模型=线模式工具.解析(政策结构,待验)
    附加=None if 模型.additionalWritableRoots is None else tuple(模型.additionalWritableRoots)
    return 线政策(模型.mode,模型.workspaceRoot,附加,模型.sessionId)

def 目录项模式(待验:object)->list:
    '目录子项数组'
    if not isinstance(待验,list):
        raise ssh错误('需要目录项')
    结果=[]
    for 目录项 in 待验:
        模型=线模式工具.解析(目录项结构,目录项)
        结果.append(线目录项(模型.name,模型.type,线目标(模型.target.targetKey,模型.target.displayPath),模型.version,模型.size))
    return 结果

def 写结果模式(待验:object)->线写结果:
    '写观察'
    模型=线模式工具.解析(写结果结构,待验)
    return 线写结果(模型.operation,模型.version,模型.before,模型.after)

def 编辑结果模式(待验:object)->线编辑结果:
    '编辑观察'
    模型=线模式工具.解析(编辑结果结构,待验)
    return 线编辑结果(模型.version,模型.before,模型.after)

def 意图模式(待验:object)->线意图:
    '写意图'
    模型=线模式工具.解析(意图结构,待验)
    return 线意图(模型.kind,模型.version)

def 编辑模式(待验:object)->线编辑:
    '字面量编辑'
    模型=线模式工具.解析(编辑结构,待验)
    return 线编辑(模型.oldString,模型.newString,模型.replaceAll)

def 启动模式(待验:object)->线启动:
    '普通或终端启动'
    模型=线模式工具.解析(启动结构,待验)
    参数=None if 模型.argv is None else tuple(模型.argv)
    标准流=None if 模型.stdio is None else 收标准流(模型.stdio)
    终端=None if 模型.terminal is None else 收终端(模型.terminal)
    return 线启动(参数,模型.cwd,模型.env,模型.graceMs,标准流,终端)

def 握手模式(待验:object)->线握手:
    '连接握手'
    模型=线模式工具.解析(握手结构,待验)
    return 线握手(模型.protocol,模型.hash,模型.kind,模型.platform,模型.interpreterVersion,模型.executable,模型.root,模型.workspace,模型.bootstrapHash)

def 流端点模式(待验:object)->线流端点:
    '流坐标'
    模型=线模式工具.解析(流端点结构,待验)
    return 线流端点(模型.path,模型.capability)

def 结局模式(待验:object)->线结局:
    '退出事实'
    模型=线模式工具.解析(结局结构,待验)
    return 线结局(模型.exitCode,模型.signal)

def 前台模式(待验:object)->线前台|None:
    '终端前台观测，可空'
    if 待验 is None:
        return None
    模型=线模式工具.解析(前台结构,待验)
    return 线前台(模型.processGroupId,模型.inputWaiting)

def 终端活动模式(待验:object)->线终端活动:
    '命令解释器活动观测'
    模型=线模式工具.解析(终端活动结构,待验)
    return 线终端活动(模型.state,模型.revision)

@数据类(frozen=True)
class 线目标:
    '校验后的文件系统目标'
    目标键:str
    展示路径:str

    def 转字典(自身)->dict:
        '写回线协议字典'
        return {'targetKey':自身.目标键,'displayPath':自身.展示路径}

@数据类(frozen=True)
class 线信息:
    '校验后的状态元数据'
    版本:str
    类型:str
    大小:object=None

@数据类(frozen=True)
class 线政策:
    '校验后的文件效果政策'
    模式:str
    工作区根:str
    附加可写根:tuple|None=None
    会话号:str|None=None

@数据类(frozen=True)
class 线目录项:
    '校验后的目录子项'
    名称:str
    类型:str
    目标:线目标
    版本:str|None=None
    大小:object=None

@数据类(frozen=True)
class 线写结果:
    '校验后的写观察'
    操作:str
    版本:str
    之前:str|None
    之后:str

@数据类(frozen=True)
class 线编辑结果:
    '校验后的编辑观察'
    版本:str
    之前:str
    之后:str

@数据类(frozen=True)
class 线意图:
    '校验后的写意图'
    种类:str
    版本:str|None=None

@数据类(frozen=True)
class 线编辑:
    '校验后的字面量编辑'
    旧文本:str
    新文本:str
    全部替换:bool

    def 转字典(自身)->dict:
        '写回线协议字典'
        return {'oldString':自身.旧文本,'newString':自身.新文本,'replaceAll':自身.全部替换}

@数据类(frozen=True)
class 线收集模式:
    '校验后的有界收集'
    最大字节:int
    溢出最大字节:int|None=None

@数据类(frozen=True)
class 线标准流:
    '校验后的三路标准流处置'
    标准输入:object=None
    标准输出:object=None
    标准错误:object=None
    控制:str|None=None

    def 转字典(自身)->dict:
        '写回三路输入输出认的字典'
        结果={}
        if 自身.标准输入 is not None:
            结果['stdin']=自身.标准输入
        if 自身.标准输出 is not None:
            结果['stdout']=自身.标准输出 if isinstance(自身.标准输出,str) else {'maxBytes':自身.标准输出.最大字节}
        if 自身.标准错误 is not None:
            结果['stderr']=自身.标准错误 if isinstance(自身.标准错误,str) else {'maxBytes':自身.标准错误.最大字节}
        if 自身.控制 is not None:
            结果['control']=自身.控制
        return 结果

@数据类(frozen=True)
class 线终端:
    '校验后的终端启动参数'
    行数:int=0
    列数:int=0
    终端类型:str=''
    观测命令活动:bool=False

def 收标准流(数据:object)->线标准流:
    '把 stdio 字典收成对象'
    if type(数据) is not dict:
        raise ssh错误('需要 stdio 对象')
    return 线标准流(
        数据['stdin'] if 'stdin' in 数据 else None,
        线模式工具.收流模式(数据['stdout'] if 'stdout' in 数据 else None),
        线模式工具.收流模式(数据['stderr'] if 'stderr' in 数据 else None),
        数据['control'] if 'control' in 数据 else None,
    )

def 收终端(数据:object)->线终端:
    '把 terminal 字典收成对象'
    if type(数据) is not dict:
        raise ssh错误('需要 terminal 对象')
    行数=数据['rows'] if 'rows' in 数据 else 0
    列数=数据['cols'] if 'cols' in 数据 else 0
    终端类型=数据['terminalType'] if 'terminalType' in 数据 else ''
    观测=数据['shellActivity'] is True if 'shellActivity' in 数据 else False
    return 线终端(行数,列数,终端类型,观测)

@数据类(frozen=True)
class 线启动:
    '校验后的普通或终端启动'
    参数:tuple|None=None
    工作目录:str|None=None
    环境:dict|None=None
    宽限毫秒:int|None=None
    标准流:线标准流|None=None
    终端:线终端|None=None

@数据类(frozen=True)
class 线握手:
    '校验后的连接握手'
    协议:int
    摘要:str
    种类:str
    平台:str
    解释器版本:str
    可执行文件:str
    根:str
    工作区:str
    引导摘要:str|None=None

@数据类(frozen=True)
class 线流端点:
    '校验后的流坐标'
    路径:str
    能力:str

@数据类(frozen=True)
class 线准备结果:
    '校验后的预留应答'
    标识:str
    流表:dict

@数据类(frozen=True)
class 线结局:
    '校验后的退出事实'
    退出码:int|None=None
    信号:str|None=None

@数据类(frozen=True)
class 线输出快照:
    '校验后的收集尾'
    尾:str
    总字节:int

@数据类(frozen=True)
class 线完成:
    '校验后的 process.done 应答'
    结局:线结局
    溢出:dict
    收集:dict

@数据类(frozen=True)
class 线前台:
    '校验后的终端前台观测'
    进程组号:int
    等待输入:bool

@数据类(frozen=True)
class 线终端活动:
    '校验后的命令解释器活动观测'
    状态:str
    修订:int
