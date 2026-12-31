'宿主文件系统上的溢出存储'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ..溢出 import 溢出插件,溢出引用
lazy from . import 存储
lazy from .存储 import 私有根,保存文本文件
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..溢出 import 保存请求

__all__=['本地溢出配置','检索提示','本地溢出插件']
检索提示='用 read 的 offset/limit，或 grep 这个路径，在其中搜索。'


class 本地溢出配置(BaseModel):
    '本地溢出存储的配置。root 缺席时用本进程私有临时目录，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    根目录:str|None=Field(None,alias='root',description='溢出文件的根目录')

class 本地溢出插件(溢出插件):
    '文件落在根目录的 session-哈希 下。名字不可预测，仅所有者可写'
    Config=本地溢出配置

    def __init__(自身,上下文:上下文,配置:本地溢出配置):
        '配置里的 root，否则用本进程的私有临时目录'
        super().__init__(上下文)
        if 配置.根目录 is not None:
            自身.根目录=os.path.abspath(配置.根目录)
        else:
            自身.根目录=私有根()

    def 保存文本(自身,请求:保存请求)->溢出引用:
        '把请求里的全文写入会话目录，返回路径定位器'
        路径,字节数=保存文本文件(自身.根目录,请求.会话标识,请求.建议名,请求.内容)
        return 溢出引用(路径,字节数,检索提示)

default=本地溢出插件
