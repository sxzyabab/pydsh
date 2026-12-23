'JSON 存储后端：配置根下每个单元一份人类可读文档，用原子替换发布'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import os
from ...依赖.schemastery import 字符串字段,字典字段
from ...基础设施.通用工具 import 建私有目录
from ..存储 import 存储后端
from ..存储 import 存储后端服务键
from . import 原子,格式,单单元,按记录单元
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..存储 import 键值单元描述符,键值单元

配置模式=字典字段(字典结构={'root':字符串字段()})
配置=配置模式

class Json存储后端(存储后端):
    '拥有文件树根。打开表和关闭用存储后端的'
    def __init__(自身,根:str):
        super().__init__()
        自身._根=根
        自身.kv=自身

    def open(自身,描述符:键值单元描述符)->键值单元:
        '打开一个单元。同一名字只能有一个活句柄'
        释放=自身._占用(描述符,'json 后端已关闭')
        建私有目录(自身._根)
        if 描述符.布局=='per-record':
            单元=按记录单元.按记录Json单元(描述符,os.path.join(自身._根,描述符.名称),释放)
        else:
            单元=单单元.打开单单元(描述符,自身._根,释放)
        return 自身._登记(描述符.名称,单元)


class 存储json插件:
    '在存储枢纽上注册 json 后端，并提供对应的生命周期服务'
    依赖=['storage']
    Config=配置模式

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        后端=Json存储后端(配置值['root'])
        def 副作用()->可调用:
            '拆除时先注销名字，再关介质'
            注销=上下文.storage.backend.register('json',后端)
            def 拆除():
                注销()
                后端.close()
            return 拆除
        上下文.副作用(副作用)
        上下文.提供服务(存储后端服务键('json'),后端)

__all__=[
    '原子','格式','单单元','按记录单元',
    'Json存储后端','配置','配置模式','存储json插件',
]

default=存储json插件