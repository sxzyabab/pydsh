'''语言服务器能力缝的查询、位置与结果。进程内只传这些对象。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

语言服务器操作=('goToDefinition','findReferences','goToImplementation','hover')

__all__=[
    '语言服务器操作',
    '语言服务器位置','语言服务器范围','语言服务器查询请求','语言服务器提供方查询',
    '语言服务器定位','语言服务器悬停','语言服务器定位结果','语言服务器悬停结果',
    '扩展语言项','语言服务器路由',
]


@数据类(frozen=True)
class 语言服务器位置:
    '零基 UTF-16 光标坐标'
    行:int
    字符:int

    def 转字典(自身)->dict:
        '写成工具与线协议共用的行列字典'
        return {'line':自身.行,'character':自身.字符}


@数据类(frozen=True)
class 语言服务器范围:
    '零基半开区间'
    起点:语言服务器位置
    终点:语言服务器位置

    def 转字典(自身)->dict:
        '写成起止位置字典'
        return {'start':自身.起点.转字典(),'end':自身.终点.转字典()}


@数据类(frozen=True)
class 语言服务器查询请求:
    '调用方交给能力缝的一次查询'
    操作:str
    文件路径:str
    位置:语言服务器位置
    工作区根:str


@数据类(frozen=True)
class 语言服务器提供方查询:
    '能力缝补上语言标识后交给提供方的查询'
    操作:str
    文件路径:str
    位置:语言服务器位置
    工作区根:str
    语言标识:str


@数据类(frozen=True)
class 语言服务器定位:
    '一处导航结果'
    网址:str
    范围:语言服务器范围

    def 转字典(自身)->dict:
        '写成工具输出字典'
        return {'uri':自身.网址,'range':自身.范围.转字典()}


@数据类(frozen=True)
class 语言服务器悬停:
    '归一后的悬停正文'
    内容:str
    范围:语言服务器范围|None=None

    def 转字典(自身)->dict:
        '写成工具输出字典。没有范围时省略该键'
        结果={'contents':自身.内容}
        if 自身.范围 is not None:
            结果['range']=自身.范围.转字典()
        return 结果


@数据类(frozen=True)
class 语言服务器定位结果:
    '定义、引用、实现的封闭结果'
    定位:tuple
    已解析工作区网址:str

    def 转字典(自身)->dict:
        '写成工具输出字典'
        定位列表=[]
        for 一项 in 自身.定位:
            定位列表.append(一项.转字典())
        return {
            'kind':'locations',
            'locations':定位列表,
            'resolvedWorkspaceUri':自身.已解析工作区网址,
        }


@数据类(frozen=True)
class 语言服务器悬停结果:
    '悬停的封闭结果。没有悬停时悬停为空'
    悬停:语言服务器悬停|None

    def 转字典(自身)->dict:
        '写成工具输出字典'
        if 自身.悬停 is None:
            return {'kind':'hover','hover':None}
        return {'kind':'hover','hover':自身.悬停.转字典()}


@数据类(frozen=True)
class 扩展语言项:
    '一条扩展名到语言标识的映射'
    扩展名:str
    语言标识:str


@数据类(frozen=True)
class 语言服务器路由:
    '一条已发布的扩展名路由'
    提供方:object
    语言标识:str
