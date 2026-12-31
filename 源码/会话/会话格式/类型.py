'耐久会话 JSON 边界与当前格式目录的类型约定'
from __future__ import annotations
lazy from typing import Literal,NotRequired,Protocol,TypedDict

会话格式json原始量=None|bool|int|float|str#耐久会话 JSON 边界接纳的标量值

class 会话格式头(TypedDict):#当前格式的逻辑会话元数据；落盘与跨线白名单，保持驼峰键
    version:int
    id:str
    createdAt:int
    cwd:NotRequired[str]
    parentSession:NotRequired[str]
    isSeeded:bool
    origin:NotRequired[Literal['subagent']]
    delegationDepth:int
    agentPreset:NotRequired[str]

class 会话格式事件(TypedDict):#一条已解码逻辑会话事件；落盘与跨线白名单，保持驼峰键
    type:str
    seq:int
    time:int
    data:object#会话格式 json 值

会话格式恢复策略=('strict','recoverable')

class 会话格式编解码器(Protocol):
    '格式特定物理 JSON 编解码器'
    @property
    def 版本(自身)->int:
        '版本'
        ...#协议桩
    def 解码头(自身,值:object)->dict:
        '把一个物理头解码为与体无关的逻辑元数据'
        ...#协议桩
    def 建解码器(自身,头值:object,恢复:str)->object:
        '以显式失败策略创建逐行解码器'
        ...#协议桩

class 会话格式当代编码器(Protocol):
    '当代物理记录编码器'
    def 编码头(自身,会话头:dict,继承事件数:int)->dict:
        '为一份当代产物编码物理头记录'
        ...#协议桩
    def 编码事件(自身,事件:dict)->dict:
        '把一条当代逻辑事件编码为一条物理记录'
        ...#协议桩

class 会话格式目录(Protocol):
    '构建静态物理编解码器分发与当前格式恢复'
    @property
    def 当前版本(自身)->int:
        '当代版本'
        ...#协议桩
    def 读取头(自身,头值:object)->dict:
        '不读事件行地分类并翻译一头'
        ...#协议桩
    def 创建恢复(自身,头值:object,选项:dict)->object:
        '创建一次单遍物理行恢复为当代逻辑事件'
        ...#协议桩
    def 编码当代头(自身,会话头:dict,继承事件数:int)->dict:
        '编码一条当代物理头记录'
        ...#协议桩
    def 编码当代事件(自身,事件:dict)->dict:
        '编码一条当代物理事件记录'
        ...#协议桩

class 会话格式恢复(Protocol):
    '终值为当代逻辑产物的物理行恢复'
    @property
    def 头(自身)->dict:
        '体解码前可用的当代逻辑头'
        ...#协议桩
    def 解码行(自身,行值:object):
        '按文件顺序解码一行物理行'
        ...#协议桩
    def 完成(自身)->dict:
        '完成解码器并返回当代产物'
        ...#协议桩
