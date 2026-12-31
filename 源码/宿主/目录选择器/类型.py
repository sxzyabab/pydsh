'目录选择缝的浏览一层长什么样。只有结构，没有运行时'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 目录选择器错误

__all__=['目录项','目录列表']


@数据类(frozen=True)
class 目录项:
    '浏览器的一行'
    名称:str#根屑带完整路径
    路径:str#宿主绝对路径，客户端不拼接
    隐藏:bool#POSIX 上点开头算隐藏

    @classmethod
    def 从原始(类,数据:object)->目录项:
        '从线路字典读出一行'
        if type(数据) is not dict:
            raise 目录选择器错误('','目录项必须是对象')
        return 类(数据['name'],数据['path'],数据['hidden'])

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'name':自身.名称,'path':自身.路径,'hidden':自身.隐藏}


@数据类(frozen=True)
class 目录列表:
    '一层及其祖先'
    路径:str#被列目录的绝对路径
    家目录:str#面包屑 Home 落在这里
    屑:tuple#每屑可跳，隐藏恒为假
    条目:tuple#按名排序，含目录符号链接
    截断:bool#尾部被截，隐藏行计入上限

    @classmethod
    def 从原始(类,数据:object)->目录列表:
        '从线路字典读出一层'
        if type(数据) is not dict:
            raise 目录选择器错误('','目录列表必须是对象')
        屑=[]
        for 一项 in 数据['crumbs']:
            屑.append(目录项.从原始(一项))
        条目=[]
        for 一项 in 数据['entries']:
            条目.append(目录项.从原始(一项))
        return 类(数据['path'],数据['home'],tuple(屑),tuple(条目),数据['truncated'])

    def 转字典(自身)->dict:
        '写成线路字典'
        return {
            'path':自身.路径,
            'home':自身.家目录,
            'crumbs':[一项.转字典() for 一项 in 自身.屑],
            'entries':[一项.转字典() for 一项 in 自身.条目],
            'truncated':自身.截断,
        }
