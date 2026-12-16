'线协议 JSON 结构的模式。模式接受原始值并返回只含已给字段的 dict；不合法抛 ssh错误'
import re,uuid
from typing import Annotated,Literal
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    ValidationError,
    field_validator,
    model_validator,
)
from ...依赖.工具 import 二进制
from .异常 import ssh错误
from .协议 import ssh协议版本
__all__=[
    'ssh错误','进程标识','文本流标识','进程标识模式','文本流标识模式','远端路径',
    '目标模式','信息模式','路径信息模式','政策模式','目录项模式','意图模式','编辑模式',
    '写结果模式','编辑结果模式','环境模式','启动模式','握手模式','流端点模式','解析准备结果',
    '结局模式','输出快照模式','输出快照帧上限','完成模式','前台模式','终端活动模式','信息可空模式','路径信息可空模式',
]

uuid形态=re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\Z',re.ASCII)
哈希形态=re.compile(r'^[0-9a-f]{64}\Z',re.ASCII)
base64形态=re.compile(r'^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?\Z',re.ASCII)

def 认uuid(待验):
    'UUID 文本'
    if not isinstance(待验,str) or uuid形态.match(待验) is None:
        raise ValueError('需要 UUID')
    uuid.UUID(待验)#正则过了还要核版本和分组
    return 待验

def 认哈希(待验):
    '小写 SHA-256 十六进制'
    if not isinstance(待验,str) or 哈希形态.match(待验) is None:
        raise ValueError('需要 SHA-256 十六进制摘要')
    return 待验

def 认base64(待验):
    '规范 base64 文本，且可解码'
    if not isinstance(待验,str) or base64形态.match(待验) is None:
        raise ValueError('需要 base64 尾部')
    二进制.从base64(待验)
    return 待验

def 认绝对路径(待验):
    '非空、以 / 起、不含空字节'
    if not isinstance(待验,str) or len(待验)==0 or not 待验.startswith('/') or '\0' in 待验:
        raise ValueError('需要绝对 POSIX 路径')
    return 待验

绝对路径=Annotated[str,AfterValidator(认绝对路径)]
摘要=Annotated[str,AfterValidator(认哈希)]
base64文本=Annotated[str,AfterValidator(认base64)]
uuid文本=Annotated[str,AfterValidator(认uuid)]

class 线结构(BaseModel):
    '线协议对象：额外字段一律拒绝，类型不做宽松转换'
    model_config=ConfigDict(extra='forbid',strict=True)#与上游 strict 对象同义

def 错误摘要(错误):
    '把校验失败收成一行，带字段路径'
    片段=[]
    for 项 in 错误.errors():
        位置='.'.join(str(段) for 段 in 项['loc'])
        片段.append(位置+': '+项['msg'])
    return '; '.join(片段)

def 解析(结构,待验):
    '校验成结构，只交出调用方确实给了的字段'
    try:
        模型=结构.model_validate(待验)
    except ValidationError as 错误:
        raise ssh错误(错误摘要(错误)) from None
    if not isinstance(待验,dict):
        raise ssh错误('需要对象')
    已校验=模型.model_dump(exclude_unset=True)
    return {字段名:已校验[字段名] for 字段名 in 结构.model_fields if 字段名 in 已校验}

def 进程标识(原始):
    '承认辅助协议进程身份'
    return 原始

def 文本流标识(原始):
    '承认辅助协议文本迭代器身份'
    return 原始

def 远端路径(待验):
    '非空、以 / 起、不含空字节'
    try:
        return 认绝对路径(待验)
    except ValueError:
        raise ssh错误('需要绝对 POSIX 路径') from None

def 认非负数值(待验):
    '尺寸可为空，给了就必须非负'
    if 待验 is not None and 待验<0:
        raise ValueError('需要非负大小')
    return 待验

非负尺寸=Annotated[int|float|None,AfterValidator(认非负数值)]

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
    def 核对版本(自身):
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

def 环境模式(待验):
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

def 认非负整数(待验):
    '必须是非负整数，布尔不算'
    if not isinstance(待验,int) or isinstance(待验,bool) or 待验<0:
        raise ValueError('需要非负整数')
    return 待验

非负整数=Annotated[int,AfterValidator(认非负整数)]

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
    def 核对协议(类,待验):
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

def 认uuid文本(待验):
    'UUID 文本，不合法则抛 ssh错误'
    try:
        return 认uuid(待验)
    except ValueError:
        raise ssh错误('需要 UUID') from None

def 进程标识模式(待验):
    '解析进程 id'
    return 进程标识(认uuid文本(待验))

def 文本流标识模式(待验):
    '解析文本迭代器 id'
    return 文本流标识(认uuid文本(待验))

def 目标模式(待验):
    '文件系统目标'
    return 解析(目标结构,待验)

def 信息模式(待验):
    'stat 元数据'
    return 解析(信息结构,待验)

def 路径信息模式(待验):
    'lstat 元数据'
    return 解析(路径信息结构,待验)

def 信息可空模式(待验):
    'stat 元数据，或空'
    if 待验 is None:
        return None
    return 解析(信息结构,待验)

def 路径信息可空模式(待验):
    'lstat 元数据，或空'
    if 待验 is None:
        return None
    return 解析(路径信息结构,待验)

def 政策模式(待验):
    '文件效果政策'
    return 解析(政策结构,待验)

def 目录项模式(待验):
    '目录子项数组'
    if not isinstance(待验,list):
        raise ssh错误('需要目录项')
    return [解析(目录项结构,目录项) for 目录项 in 待验]

def 写结果模式(待验):
    '写观察'
    return 解析(写结果结构,待验)

def 编辑结果模式(待验):
    '编辑观察'
    return 解析(编辑结果结构,待验)

def 意图模式(待验):
    '写意图'
    return 解析(意图结构,待验)

def 编辑模式(待验):
    '字面量编辑'
    return 解析(编辑结构,待验)

def 启动模式(待验):
    '普通或终端启动'
    return 解析(启动结构,待验)

def 握手模式(待验):
    '连接握手'
    return 解析(握手结构,待验)

def 流端点模式(待验):
    '流坐标'
    return 解析(流端点结构,待验)

def 解析准备结果(待验):
    '预留应答'
    return 解析(准备结果结构,待验)

def 结局模式(待验):
    '退出事实'
    return 解析(结局结构,待验)

def 输出快照模式(待验):
    '收集尾'
    return 解析(输出快照结构,待验)

def 输出快照帧上限(最大字节):
    '按收集预算封顶'
    return min(64*1024*1024,最大字节*2+1024)

def 完成模式(待验):
    'process.done 应答'
    return 解析(完成结构,待验)

def 前台模式(待验):
    '终端前台观测，可空'
    if 待验 is None:
        return None
    return 解析(前台结构,待验)

def 终端活动模式(待验):
    '命令解释器活动观测'
    return 解析(终端活动结构,待验)
