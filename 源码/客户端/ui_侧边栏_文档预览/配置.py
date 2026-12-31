'Host 配置与浏览器文档预览共用的缓存上限'
from __future__ import annotations
lazy from typing import Annotated
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ...配置.配置 import 易变

__all__=['办公上限','表格上限','预览配置']


class 办公上限(BaseModel):
    'Office 预览的缓存与并发上限'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    缓存条目:Annotated[int,易变()]=Field(
        8,alias='maxCachedEntries',ge=1,description='缓存多少份转换结果')
    缓存字节:Annotated[int,易变()]=Field(
        64*1024*1024,alias='maxCachedBytes',ge=1,description='缓存的总字节上限')
    待处理:Annotated[int,易变()]=Field(8,alias='maxPending',ge=1,description='同时排队多少份转换')
    读取者:Annotated[int,易变()]=Field(32,alias='maxReaders',ge=1,description='同时打开多少份读取')


class 表格上限(BaseModel):
    '表格预览的字节、格子与时限'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大字节:Annotated[int,易变()]=Field(
        16*1024*1024,alias='maxBytes',ge=1,description='一份表格的字节上限')
    最大格子:Annotated[int,易变()]=Field(250000,alias='maxCells',ge=1,description='一张表的格子上限')
    超时毫秒:Annotated[int,易变()]=Field(
        15000,alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次解析的时限')


class 预览配置(BaseModel):
    '文档预览的部署上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    办公:Annotated[办公上限,易变()]=Field(
        default_factory=办公上限,alias='office',description='Office 预览上限')
    表格:Annotated[表格上限,易变()]=Field(
        default_factory=表格上限,alias='excel',description='表格预览上限')
    新文件预览:Annotated[bool,易变()]=Field(
        False,alias='newFilePreview',description='新建文件是否直接开预览')
