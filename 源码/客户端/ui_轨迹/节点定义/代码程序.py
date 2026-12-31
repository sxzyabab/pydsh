'PTC 代码程序：从已记录的工具参数与 schema 取回可回放的程序'
from __future__ import annotations
lazy import json
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ..支撑.轨迹记录 import 账本格

__all__=['代码程序','编程工具调用名']

编程工具调用名='run_code'#PTC 入口的记录名
类型脚本提示=re.compile(r'\bTypeScript\b',re.I)#schema 里的语言提示
python提示=re.compile(r'\bPython\b',re.I)#schema 里的语言提示


@数据类(frozen=True)
class 代码程序:
    '一次 PTC 调用里可回放的程序：原文、源码、说明、参数与语言'
    原文:str
    源码:str
    说明:str
    参数:dict
    语言:str|None=None

    @staticmethod
    def 记录对象(值:object)->dict|None:
        '对象记录；数组与标量不是'
        if isinstance(值,dict):
            return 值
        return None

    @classmethod
    def 解析记录(类,原文:object)->dict|None:
        '把 JSON 对象串解析成记录'
        if 原文 is None:
            return None
        try:
            return 类.记录对象(json.loads(原文))
        except json.JSONDecodeError:
            return None

    @classmethod
    def 从格(类,格:账本格)->代码程序|None:
        '从已记录工具参数与 schema 取出程序。其它工具或非法参数则 None'
        if 格.种类 not in ('tool','subtool'):
            return None
        if 格.工具名!=编程工具调用名 or 格.输入详情 is None:
            return None
        参数=类.解析记录(格.输入详情)
        if 参数 is None or not isinstance(参数.get('code'),str):
            return None

        #说明优先用字段，空则取第一行非空代码
        说明=参数.get('description')
        if 说明 is not None and not isinstance(说明,str):
            return None
        if isinstance(说明,str) and 说明.strip()!='':
            描述=说明
        else:
            描述=''
            for 行 in 参数['code'].splitlines():
                if 行.strip()!='':
                    描述=行.strip()
                    break
        return 类(
            原文=格.输入详情,源码=参数['code'],说明=描述,参数=参数,
            语言=类.判语言(格.结构详情),
        )

    @classmethod
    def 判语言(类,schema原文:object)->str|None:
        'schema 的代码说明里两种语言互斥才标出来'
        模式=类.解析记录(schema原文)
        if 模式 is None:
            return None
        参数=类.记录对象(模式.get('parameters'))
        属性=类.记录对象(None if 参数 is None else 参数.get('properties'))
        代码说明=None if 属性 is None else 类.记录对象(属性.get('code'))
        描述文本=None if 代码说明 is None else 代码说明.get('description')
        if not isinstance(描述文本,str):
            return None
        是类型脚本=类型脚本提示.search(描述文本) is not None
        是Python=python提示.search(描述文本) is not None
        if 是类型脚本==是Python:
            return None
        return 'typescript' if 是类型脚本 else 'python'
