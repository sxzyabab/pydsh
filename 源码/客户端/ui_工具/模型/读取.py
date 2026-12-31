'读取的解析。读信封与行窗口都从已结算结果里取'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ....工具 import 工作区路径
lazy from .工具块 import 工具块读取

__all__=['读取行','读取卡片','读取元数据','读取解析']

聊天读取最大行数=8
读信封=re.compile(r'^<path>[^\n]*</path>\n<type>file</type>\n<content>\n([\s\S]*)\n</content>$')
读取工具名='read'


@数据类(frozen=True)
class 读取行:
    '一行窗口输出'
    行号:int
    行文:str


@数据类(frozen=True)
class 读取卡片:
    '''一次读取的只读材料。

    标签是缩写到工作目录或家目录的短路径，行列表是这一次读到的窗口。'''
    标签:str
    行列表:tuple
    总行:int
    语言:str|None=None

    def 计算份额(自身)->dict:
        '交给 读取块 的份额。键名是内容块的组件协议原文'
        份额={
            'label':自身.标签,
            'lines':[{'number':行.行号,'text':行.行文} for 行 in 自身.行列表],
            'totalLines':自身.总行,
        }
        if 自身.语言 is not None:
            份额['lang']=自身.语言
        return 份额


@数据类(frozen=True)
class 读取元数据:
    '结果元数据里的读取窗口。行号递增且不超过总行数'
    路径:str
    偏移:int
    行列表:tuple
    总行:int
    语言:str|None


class 读取解析:
    '读取调用与结果的读法'

    @staticmethod
    def 是正整数(值:object)->bool:
        '至少为 1 的整数'
        return type(值) is int and 值>=1

    @classmethod
    def 是读取调用(类,块:dict)->bool:
        'read，且 path 非空，offset 与 limit 若有则是正整数'
        已解析=工具块读取.解析调用(块)
        if 已解析 is None or 已解析.名称!=读取工具名:
            return False
        参数=已解析.参数
        路径=参数.get('file_path')
        if type(路径) is not str or 路径.strip()=='':
            return False
        if 'offset' in 参数 and not 类.是正整数(参数['offset']):
            return False
        if 'limit' in 参数 and not 类.是正整数(参数['limit']):
            return False
        return True

    @classmethod
    def 读元数据(类,元数据:object)->读取元数据|None:
        '行号递增且不超过总行数'
        if type(元数据) is not dict:
            return None
        路径=元数据.get('path')
        偏移=元数据.get('offset')
        原始行=元数据.get('lines')
        总行=元数据.get('totalLines')
        语言=元数据.get('lang')
        if type(路径) is not str or type(偏移) is not int or 偏移<1:
            return None
        if type(总行) is not int or 总行<0 or type(原始行) is not list:
            return None
        if 'lang' in 元数据 and type(语言) is not str:
            return None
        收窄=[]
        上一=偏移-1
        for 行 in 原始行:
            if type(行) is not dict:
                return None
            号=行.get('number')
            文=行.get('text')
            if type(号) is not int or 号<1 or 号<=上一:
                return None
            if 号>总行 or type(文) is not str:
                return None
            上一=号
            收窄.append(读取行(行号=号,行文=文))
        return 读取元数据(
            路径=路径,偏移=偏移,行列表=tuple(收窄),总行=总行,语言=语言)

    @classmethod
    def 解析读取调用行(类,块:dict)->int|None:
        '参数里至少为 1 的 offset。没有则为 None，供打开文件时落到那一行'
        if not 类.是读取调用(块):
            return None
        已解析=工具块读取.解析调用(块)
        偏移=已解析.参数.get('offset')
        return 偏移 if 类.是正整数(偏移) else None

    @classmethod
    def 解析读取卡片(类,块:dict,会话工作区:str|None=None,主目录:str|None=None)->读取卡片|None:
        '已结算的根读取卡。进行中、失败或信封不完整时给 None'
        if 块.get('parentCallId') is not None or 'kind' not in 块 or 块.get('isError'):
            return None
        if not 类.是读取调用(块):
            return None
        元数据=类.读元数据(块.get('meta'))
        if 元数据 is None:
            return None
        文本=工具块读取.计算单结果文本(块)
        if 文本 is None or 读信封.search(文本) is None:
            return None
        return 读取卡片(
            标签=工作区路径.工作区路径工具.缩写家目录路径(
                工作区路径.工作区路径工具.相对化到工作目录(元数据.路径,会话工作区),主目录),
            行列表=元数据.行列表,
            总行=元数据.总行,
            语言=元数据.语言,
        )
