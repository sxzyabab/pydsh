'每轮工作区变更摘要、宣告事件与服务面'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field
__all__=[
    '工作区变更文件','快照标识','工作区变更摘要','差异块','文本差异','拒绝差异',
    '工作区变更服务字段','工作区变更配置',
]

工作区变更服务字段=('摘要','差异')


class 工作区变更配置(BaseModel):
    '快照、捕获与对比的限额。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    超时毫秒:int=Field(3000,alias='timeoutMs',ge=1,description='一次版本库操作的墙钟上限')
    输出最大字节:int=Field(8*1024*1024,alias='outputMaxBytes',ge=1,description='版本库输出的收集上限')
    最大文件数:int=Field(500,alias='maxFiles',ge=1,description='一次最多列多少个变更文件')
    最大文件字节:int=Field(2*1024*1024,alias='maxFileBytes',ge=1,description='单个文件的字节上限')
    差异超时毫秒:int=Field(100,alias='diffTimeoutMs',ge=1,description='一次差异计算的墙钟上限')

@数据类(frozen=True)
class 工作区变更文件:
    '一条变更文件。二进制与过大只在为真时写进线字典，缺席表示假'
    路径:str
    展示:str
    增加:int
    删除:int
    二进制:bool=False
    过大:bool=False

    def 转字典(自身)->dict:
        '摘要 files 项。出现且非真的 binary、oversized 会被客户端判为非法'
        结果={'path':自身.路径,'display':自身.展示,'added':自身.增加,'deleted':自身.删除}
        if 自身.二进制:
            结果['binary']=True
        if 自身.过大:
            结果['oversized']=True
        return 结果

@数据类(frozen=True)
class 快照标识:
    '一轮起止的 git tree 标识'
    之前:str
    之后:str

    def 转字典(自身)->dict:
        '摘要里的 snapshot'
        return {'before':自身.之前,'after':自身.之后}

@数据类(frozen=True)
class 工作区变更摘要:
    '一轮变更摘要。快照缺席表示这一轮没有 tree'
    回合:int
    工作目录:str
    文件表:tuple
    合计:int
    增加:int
    删除:int
    快照:快照标识=None

    def 转字典(自身)->dict:
        'workspaceChanges.摘要 交回的原键字典'
        结果={'turn':自身.回合,'cwd':自身.工作目录,
            'files':[文件.转字典() for 文件 in 自身.文件表],
            'total':自身.合计,'added':自身.增加,'deleted':自身.删除}
        if 自身.快照 is not None:
            结果['snapshot']=自身.快照.转字典()
        return 结果

@数据类(frozen=True)
class 差异块:
    '一块统一差异，行文本仍带加号、减号或空格前缀'
    旧起:int
    旧行数:int
    新起:int
    新行数:int
    行表:tuple

    def 转字典(自身)->dict:
        '对比 hunks 的一项'
        return {'oldStart':自身.旧起,'oldLines':自身.旧行数,'newStart':自身.新起,'newLines':自身.新行数,'lines':list(自身.行表)}

@数据类(frozen=True)
class 文本差异:
    '可逐行对比的一份文件。before、after、coarse 必须在场'
    路径:str
    展示:str
    之前存在:bool
    之后存在:bool
    块表:tuple
    粗糙:bool

    def 转字典(自身)->dict:
        'kind 为 text 的对比'
        return {'kind':'text','path':自身.路径,'display':自身.展示,'before':自身.之前存在,'after':自身.之后存在,
            'hunks':[块.转字典() for 块 in 自身.块表],'coarse':自身.粗糙}

@数据类(frozen=True)
class 拒绝差异:
    '不提供行文的对比。种类只为 binary 或 oversized'
    种类:str
    路径:str
    展示:str

    def 转字典(自身)->dict:
        'kind 为 binary 或 oversized 的对比，不带块表'
        return {'kind':自身.种类,'path':自身.路径,'display':自身.展示}
