'检索结果的读取。grep 与 glob 的命中分组或路径列'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .工具块 import 工具块读取

__all__=['检索命中','检索文件','检索材料','检索解析']

聊天检索最大行数=8
检索工具名=('grep','glob')
命中形状='matches'
路径形状='paths'


@数据类(frozen=True)
class 检索命中:
    '一条命中的行'
    行号:int
    行文:str


@数据类(frozen=True)
class 检索文件:
    '一个文件与它命中的行'
    路径:str
    匹配列:tuple


@数据类(frozen=True)
class 检索材料:
    '''一轮检索结果的只读材料。

    形状只有命中分组与路径列两种，靠分组列是否为空区分；
    恢复提示是被截断时原文里留的定位，展开后显示在卡下面。'''
    分组列:tuple
    路径列:tuple
    截断:bool
    总计:int
    恢复提示:str|None=None

    def 计算份额(自身)->dict:
        '交给 检索块 的份额。键名是内容块的组件协议原文'
        份额={'truncated':自身.截断,'total':自身.总计}
        if len(自身.分组列)>0 or len(自身.路径列)==0:
            份额['kind']=命中形状
            份额['files']=[{
                'path':文件.路径,
                'matches':[{'lineNumber':命中.行号,'line':命中.行文} for 命中 in 文件.匹配列],
            } for 文件 in 自身.分组列]
        else:
            份额['kind']=路径形状
            份额['paths']=list(自身.路径列)
        return 份额


class 检索解析:
    'grep 与 glob 调用与结果的读法'

    @staticmethod
    def 是合法包含(包含:str)->bool:
        '空、以 ! 开头，或花括号外的逗号都不合法'
        if 包含.strip()=='' or 包含.startswith('!'):
            return False
        深度=0
        for 字符 in 包含:
            if 字符=='{':
                深度=深度+1
            elif 字符=='}':
                深度=max(0,深度-1)
            elif 字符==',' and 深度==0:
                return False
        return True

    @classmethod
    def 是检索调用(类,块:dict)->str|None:
        'grep 或 glob，参数齐全时返回工具名'
        已解析=工具块读取.解析调用(块)
        if 已解析 is None:
            return None
        名称=已解析.名称
        if 名称 not in 检索工具名:
            return None
        参数=已解析.参数
        模式=参数.get('pattern')
        if type(模式) is not str:
            return None
        if 名称=='grep' and 模式=='':
            return None
        if 名称=='glob' and 模式.strip()=='':
            return None
        if 'path' in 参数:
            路径=参数['path']
            if type(路径) is not str or 路径.strip()=='':
                return None
        if 名称=='grep' and 'include' in 参数:
            包含=参数['include']
            if type(包含) is not str or not 类.是合法包含(包含):
                return None
        return 名称

    @staticmethod
    def 读命中文件(值:object)->tuple|None:
        '每个分组的 path 与 matches 都合法'
        if type(值) is not list:
            return None
        文件列=[]
        for 文件 in 值:
            if type(文件) is not dict:
                return None
            路径=文件.get('path')
            匹配表=文件.get('matches')
            if type(路径) is not str or type(匹配表) is not list:
                return None
            收窄=[]
            for 命中 in 匹配表:
                if type(命中) is not dict:
                    return None
                行号=命中.get('lineNumber')
                行=命中.get('line')
                if type(行号) is not int or 行号<1 or type(行) is not str:
                    return None
                收窄.append(检索命中(行号=行号,行文=行))
            文件列.append(检索文件(路径=路径,匹配列=tuple(收窄)))
        return tuple(文件列)

    @staticmethod
    def 展平内容(内容:list)->str|None:
        '把内容里的文本块接起来。空则 None'
        段=[]
        for 块 in 内容:
            if type(块) is dict and 块.get('type')=='text' and type(块.get('text')) is str:
                段.append(块['text'])
        文本='\n'.join(段)
        return None if 文本=='' else 文本

    @classmethod
    def 解析检索材料(类,块:dict)->检索材料|None:
        '已结算的根检索材料。非 grep/glob、失败或元数据不合法时给 None'
        if 块.get('parentCallId') is not None or 'kind' not in 块 or 块.get('isError'):
            return None
        工具=类.是检索调用(块)
        元数据=块.get('meta')
        if 工具 is None or type(元数据) is not dict:
            return None
        截断=元数据.get('truncated')
        总计=元数据.get('total')
        if type(截断) is not bool or type(总计) is not int or 总计<0:
            return None
        恢复=类.展平内容(块['content']) if 截断 else None
        if 工具=='grep':
            if 元数据.get('shape')!=命中形状:
                return None
            分组列=类.读命中文件(元数据.get('files'))
            if 分组列 is None:
                return None
            return 检索材料(分组列=分组列,路径列=(),截断=截断,总计=总计,恢复提示=恢复)
        if 元数据.get('shape')!=路径形状:
            return None
        原始路径=元数据.get('paths')
        if type(原始路径) is not list:
            return None
        for 路径 in 原始路径:
            if type(路径) is not str:
                return None
        return 检索材料(
            分组列=(),路径列=tuple(原始路径),截断=截断,总计=总计,恢复提示=恢复)
