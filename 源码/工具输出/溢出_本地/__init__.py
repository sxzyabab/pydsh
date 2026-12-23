'宿主文件系统上的溢出存储'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os
from dataclasses import dataclass as 数据类
from ...依赖.schemastery import 字符串字段
from ..溢出 import 溢出插件,溢出引用
from . import 存储
from .存储 import 私有根,保存文本文件
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..溢出 import 保存请求

__all__=['配置模式','检索提示','本地溢出插件','本地溢出配置']

配置模式={'root':字符串字段()}
检索提示='用 read 的 offset/limit，或 grep 这个路径，在其中搜索。'

@数据类(frozen=True)
class 本地溢出配置:
    '校验后的本地溢出根目录。根目录缺席时用本进程私有临时目录'
    根目录:str|None=None

    @classmethod
    def 从原始(类,配置:dict|None)->本地溢出配置:
        '外部配置字典入口。root 缺席则根目录为空'
        if 配置 is None:
            return 类()
        if type(配置) is not dict:
            raise TypeError('本地溢出配置必须是对象')
        if 'root' not in 配置 or 配置['root'] is None:
            return 类()
        return 类(配置['root'])

class 本地溢出插件(溢出插件):
    '文件落在根目录的 session-哈希 下。名字不可预测，仅所有者可写'
    Config=配置模式

    def __init__(自身,上下文:上下文,配置:dict|None):
        '配置里的 root，否则用本进程的私有临时目录'
        super().__init__(上下文)
        已校验=本地溢出配置.从原始(配置)
        if 已校验.根目录 is not None:
            自身.根目录=os.path.abspath(已校验.根目录)
        else:
            自身.根目录=私有根()

    def 保存文本(自身,请求:保存请求)->溢出引用:
        '把请求里的全文写入会话目录，返回路径定位器'
        路径,字节数=保存文本文件(自身.根目录,请求.会话标识,请求.建议名,请求.内容)
        return 溢出引用(路径,字节数,检索提示)

default=本地溢出插件
