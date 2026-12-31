'存储枢纽的具名后端注册表。多个后端并排挂着，谁用哪一个由调用方决定'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from .异常 import 后端重复注册错误,后端未找到错误
if 仅类型检查:
    from .后端 import 存储后端
__all__=['后端注册表']

class 后端注册表:
    '名字到后端。注销只摘掉这一次注册，不关闭后端'
    def __init__(自身):
        自身._后端={}

    def register(自身,名称:str,后端:存储后端)->可调用:
        '注册一个后端，返回注销函数。同名再次注册直接拒绝'
        if 名称 in 自身._后端:
            raise 后端重复注册错误(f"存储后端 '{名称}' 已经注册")
        自身._后端[名称]=后端
        def 注销():
            #拆除后再注册时，旧的注销函数不能把新后端摘掉
            if 名称 in 自身._后端 and 自身._后端[名称] is 后端:
                del 自身._后端[名称]
        return 注销

    def get(自身,名称:str)->存储后端:
        '按名取后端。没注册时列出当前名字，方便对配置'
        if 名称 not in 自身._后端:
            后端名单=','.join(自身._后端) or '无'
            raise 后端未找到错误(f"存储后端 '{名称}' 未注册（后端名单: {后端名单}）")
        return 自身._后端[名称]
