'工作区文件搜索索引，供 `@file` 补全使用。索引在条目预算内收集相对路径，查询按前缀优先于子串截断'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os,threading
from ...基础设施.通用工具 import 路径转正斜杠,相对正斜杠路径

from concurrent.futures import Future as 并发未来
from ..文件引用 import 光标处活动令牌,格式化文件提及,文件引用候选
from .异常 import 文件引用本地错误
if 仅类型检查:
    from . import 本地文件引用配置

默认最大结果数=20
默认最大条目数=50000
默认排除目录=(#这些目录基名默认不进索引
    '.git','node_modules','dist','build','out','coverage','target',
    '.next','.nuxt','.turbo','.venv','__pycache__','.pytest_cache','.mypy_cache','.gradle',
)

__all__=[
    '默认最大结果数','默认最大条目数','默认排除目录',
    '工作区文件搜索','文件引用本地错误',
    '光标处活动令牌','格式化文件提及',
]

def 规范化查询(查询:object)->str:
    '统一斜杠并去掉首尾空白'
    return 路径转正斜杠(str(查询 or '').strip())

def 评分路径(查询:str,路径:str)->tuple|None:
    '查询为空时按路径字典序；否则优先前缀再子串'
    小写路径=路径.lower()
    小写查询=查询.lower()
    if 查询=='':
        return (0,小写路径)
    if 小写路径.startswith(小写查询):
        return (1,len(小写路径))
    位置=小写路径.find(小写查询)
    if 位置>=0:
        return (2,位置,len(小写路径))
    return None

def 计算排名键(排名项:tuple)->tuple:
    '按评分元组排序'
    return 排名项[0]

class 工作区文件搜索:
    '按工作区根目录维护有界路径索引'

    def __init__(自身,工作区根:str,配置:本地文件引用配置|None=None):
        '解析配置并记住根目录'
        自身.工作区根=os.path.abspath(工作区根)
        if 配置 is None:
            自身.最大结果=默认最大结果数
            自身.最大条目=默认最大条目数
            自身.排除=set(默认排除目录)
        else:
            自身.最大结果=配置.最大结果数
            自身.最大条目=配置.最大条目数
            自身.排除=set(配置.排除目录)
        自身._代次=0
        自身._锁=threading.Lock()
        自身._条目=None
        自身._构建中=None

    def 失效索引(自身):
        '下一次查询会重建索引'
        with 自身._锁:
            自身._代次+=1
            自身._条目=None
            自身._构建中=None

    def 拆除(自身):
        '使索引失效，不再构建'
        自身.失效索引()

    def _收集目录条目(自身,目录:str,条目列表:list,计数:list):
        '在条目预算内收集文件与目录路径'
        if 计数[0]>=自身.最大条目:
            return
        try:
            名称列表=os.listdir(目录)
        except OSError:
            return
        for 名称 in sorted(名称列表):
            if 计数[0]>=自身.最大条目:
                return
            完整=os.path.join(目录,名称)
            相对=相对正斜杠路径(完整,自身.工作区根)
            if 名称 in 自身.排除 and os.path.isdir(完整):
                continue
            try:
                是目录=os.path.isdir(完整)
            except OSError:
                continue
            种类='directory' if 是目录 else 'file'
            条目列表.append(文件引用候选(相对,种类))
            计数[0]+=1
            if 是目录:
                自身._收集目录条目(完整,条目列表,计数)

    def _确保索引(自身)->object:
        '首次查询时后台构建；并发查询共享同一 Future'
        with 自身._锁:
            if 自身._条目 is not None:
                return 自身._条目
            if 自身._构建中 is not None:
                return 自身._构建中
            未来=并发未来()
            自身._构建中=未来
            代次=自身._代次
        def 构建索引():
            '遍历工作区并填充条目'
            条目列表=[]
            计数=[0]#列表才能让内层改到同一个计数
            自身._收集目录条目(自身.工作区根,条目列表,计数)
            with 自身._锁:
                if 代次!=自身._代次:
                    未来.set_result([])
                    自身._构建中=None
                    return
                自身._条目=条目列表
                自身._构建中=None
                未来.set_result(条目列表)
        threading.Thread(target=构建索引, daemon=True).start()
        return 未来

    def 列举候选(自身,查询:object,信号:object)->list:
        '按查询排序并截断到 maxResults'
        索引未来=自身._确保索引()
        索引=索引未来.result()
        查询串=规范化查询(查询)
        排名=[]
        for 候选 in 索引:
            命中评分=评分路径(查询串,候选.路径)
            if 命中评分 is None:
                continue
            排名.append((命中评分,候选))
        排名.sort(key=计算排名键)
        结果=[]
        for 排名项 in 排名[:自身.最大结果]:
            结果.append(排名项[1])
        return 结果
