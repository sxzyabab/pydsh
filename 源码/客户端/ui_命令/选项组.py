'''选项表的分组与过滤。

分组按调用方给的组名，不排序；过滤先看标签再看说明，fuzzy-label 在组内按名称排。'''
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ..ui_基础界面组件 import 名次匹配
from .约定 import 选定选项,选定选项组

__all__=['选项分组','选项表工具','分组选项']


@数据类(frozen=True)
class 选项分组:
    '一组同名选项。没有组的行占第一次出现的那一块'
    组:选定选项组|None
    行:tuple


class 选项表工具:
    '围绕一份弹出选项表的分组与过滤'
    @staticmethod
    def 分组(选项表:tuple|list)->tuple:
        '按调用方的组名分组，不排序。没有组的行占第一次出现的那一块'
        组表={}
        for 选项 in 选项表:
            名=None if 选项.分组 is None else 选项.分组.名
            if 名 in 组表:
                组表[名].append(选项)
            else:
                组表[名]=[选项]
        结果=[]
        for 名,行 in 组表.items():
            结果.append(选项分组(组=None if 名 is None else 行[0].分组,行=tuple(行)))
        return tuple(结果)

    @staticmethod
    def 过滤(选项表:tuple|list,搜索:str,模式:str='substring')->tuple:
        '空搜索保留分组顺序。子串匹配标签和说明；fuzzy-label 在每组内按名称排序'
        查询=搜索.strip().lower()
        组表=选项表工具.分组(选项表)
        有组=False
        for 组 in 组表:
            if 组.组 is not None:
                有组=True
                break
        if 有组:
            有序=[]
            for 组 in 组表:
                有序.extend(组.行)
        else:
            有序=list(选项表)
        if 查询=='':
            return tuple(有序)
        #fuzzy-label 按组内名称排序。其余模式先对标签，对不上再看说明
        if 模式=='fuzzy-label':
            结果=[]
            for 组 in 组表:
                #按名排序只吃带 name 的字典，这里给每行套一层名字
                包装=[{'name':行.标签,'option':行} for 行 in 组.行]
                for 项 in 名次匹配.按名排序(包装,查询):
                    结果.append(项['option'])
            return tuple(结果)
        留下=[]
        for 行 in 有序:
            if 行.命中(查询):
                留下.append(行)
        return tuple(留下)

def 分组选项(选项表:tuple|list)->tuple:
    '按调用方的组名分组，不排序。没有组的行占第一次出现的那一块'
    return 选项表工具.分组(选项表)
