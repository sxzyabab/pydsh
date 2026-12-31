'请求归一化、参数化谓词与结果呈现'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ..会话查询 import 会话查询过滤非法,会话查询文本非法,会话查询游标非法,会话查询上限非法
lazy from ..会话查询 import 查询过滤
if 仅类型检查:
    from .检索数据 import 检索配置
__all__=[
    'FTS高亮开始','FTS高亮结束',
    'SQLITE最大页限制','SQLITE可移植变量上限','SQLITE_FTS5外层谓词上限',
    '检索查询工具',
    '会话检索请求','事件检索请求',
    '清洗Fts文本',
    '请求指纹',
]

FTS高亮开始='\uFDD0'#FTS5 highlight 前插标记
FTS高亮结束='\uFDD1'#FTS5 highlight 后插标记
SQLITE最大页限制=2**63-1#SQLite 有符号 64 位整数上限
SQLITE可移植变量上限=32766
SQLITE_FTS5外层谓词上限=14
空白=re.compile(r'\s+',re.ASCII)

@数据类(frozen=True)
class 会话检索请求:
    '跨会话检索的归一化请求；游标为 None 表示首页'
    查询文本:str
    会话过滤器:list
    事件过滤器:list
    页大小:int
    游标:str=None

@数据类(frozen=True)
class 谓词片段:
    '一段 WHERE 与它的绑定。外层谓词数是这一段的谓词条数'
    条件片段:str
    绑定参数:list
    外层谓词数:int

@数据类(frozen=True)
class 事件检索请求:
    '单会话事件检索的归一化请求；游标为 None 表示首页'
    会话标识:str
    查询文本:str
    过滤器:list
    页大小:int
    游标:str=None

class 检索查询工具:
    '围绕检索请求归一化、谓词拼装与结果指纹的操作'

    @staticmethod
    def 校验可移植绑定数(计数:int):
        '拒绝超出可移植绑定上限'
        if 计数>SQLITE可移植变量上限:
            raise 会话查询过滤非法(
                'session-search 请求超过 SQLite 可移植的 '+str(SQLITE可移植变量上限)+' 个变量上限；请减少过滤值',
            )

    @staticmethod
    def 校验Fts5外层谓词数(计数:int):
        '拒绝超出 FTS5 外层谓词预算'
        if 计数>SQLITE_FTS5外层谓词上限:
            raise 会话查询过滤非法(
                'session-search 请求超过 SQLite FTS5 支持的外层谓词预算 '+str(SQLITE_FTS5外层谓词上限)+'；请减少过滤器',
            )

    @staticmethod
    def 归一化查询(查询文本:object)->str:
        '校验并清洗查询文本'
        if not isinstance(查询文本,str):
            raise 会话查询文本非法('session-search 查询必须是文本')
        查询=查询文本.strip()
        查询=空白.sub(' ',查询,count=0)
        if len(查询)==0:
            raise 会话查询文本非法('session-search 查询必须包含非空白文本')
        if '\0' in 查询:
            raise 会话查询文本非法('session-search 查询不得包含 NUL')
        return 检索查询工具.清洗Fts文本(查询)

    @staticmethod
    def 物化游标(游标:object)->str|None:
        '物化可选游标'
        if 游标 is None:
            return None
        if not isinstance(游标,str):
            raise 会话查询游标非法('session-search 游标必须是文本')
        return 游标

    @staticmethod
    def 归一化限制(请求限制:object,限制:检索配置)->int:
        '归一化页大小'
        限制值=限制.默认页限制 if 请求限制 is None else 请求限制
        最大限制=min(限制.最大页限制,SQLITE最大页限制)
        if isinstance(限制值,bool) or (not isinstance(限制值,int)) or 限制值<1 or 限制值>最大限制:
            raise 会话查询上限非法(
                'session-search 的 limit 必须是 1 到 '+str(最大限制)+' 的整数',
            )
        return 限制值

    @staticmethod
    def 物化元数据过滤器(过滤器列表:object)->list:
        '物化事件元数据过滤器并拒绝 text 子句'
        if not isinstance(过滤器列表,list):
            raise 会话查询过滤非法('session-search 的 filters 必须是数组')
        for 子句 in 过滤器列表:
            种类=子句['kind'] if 'kind' in 子句 else None
            if 种类 in ('seq','time','type','surface'):
                continue
            if 种类=='text':
                raise 会话查询过滤非法(
                    'session-search 的元数据过滤器不接受文本子句',
                )
            种类缺失='"'+种类+'"' if isinstance(种类,str) else '（缺失）'
            raise 会话查询过滤非法('会话过滤器含有未知种类 '+种类缺失)
        return 查询过滤.物化事件过滤器(过滤器列表)

    @staticmethod
    def 追加列表绑定(参数列表:list,绑定项列表:tuple|list)->str:
        '追加 IN 列表绑定并返回占位符串'
        检索查询工具.校验可移植绑定数(len(参数列表)+len(绑定项列表))
        for 绑定项 in 绑定项列表:
            参数列表.append(绑定项)
        return ','.join(['?']*len(绑定项列表))

    @staticmethod
    def 追加列表(子句列表:list,参数列表:list,列:str,绑定项列表:tuple|list):
        '追加等值 IN 子句'
        if len(绑定项列表)==0:
            子句列表.append('0')#SQL 里 0 恒为假
            return
        子句列表.append(列+' IN ('+检索查询工具.追加列表绑定(参数列表,绑定项列表)+')')

    @staticmethod
    def 追加可空列表(子句列表:list,参数列表:list,列:str,绑定项列表:tuple|list):
        '追加可空 IN 子句'
        if len(绑定项列表)==0:
            子句列表.append('0')#SQL 里 0 恒为假
            return
        具体=[绑定项 for 绑定项 in 绑定项列表 if 绑定项 is not None]
        部分=[]
        if len(具体)>0:
            部分.append(列+' IN ('+检索查询工具.追加列表绑定(参数列表,具体)+')')
        if None in 绑定项列表:
            部分.append(列+' IS NULL')
        子句列表.append('('+' OR '.join(部分)+')')

    @staticmethod
    def 追加区间(子句列表:list,参数列表:list,列:str,起点:object,终点:object):
        '追加数值区间子句'
        if 起点 is not None:
            检索查询工具.校验可移植绑定数(len(参数列表)+1)
            子句列表.append('CAST('+列+' AS INTEGER) >= ?')
            参数列表.append(起点)
        if 终点 is not None:
            检索查询工具.校验可移植绑定数(len(参数列表)+1)
            子句列表.append('CAST('+列+' AS INTEGER) <= ?')
            参数列表.append(终点)

    @staticmethod
    def 构建事件Where(过滤器列表:list)->谓词片段:
        '编译事件元数据谓词'
        子句列表=[]
        参数列表=[]
        for 过滤器 in 过滤器列表:
            种类=过滤器.种类
            if 种类=='seq':
                检索查询工具.追加区间(子句列表,参数列表,'seq',过滤器.下界,过滤器.上界)
            elif 种类=='time':
                检索查询工具.追加区间(子句列表,参数列表,'time',过滤器.下界,过滤器.上界)
            elif 种类=='type':
                检索查询工具.追加列表(子句列表,参数列表,'type',过滤器.类型列表)
            elif 种类=='surface':
                检索查询工具.追加列表(子句列表,参数列表,'surface',过滤器.面位置列表)
            else:
                检索查询工具.未知过滤器(过滤器)
        检索查询工具.校验Fts5外层谓词数(len(子句列表))
        return 谓词片段(' AND '.join(子句列表),参数列表,len(子句列表))

    @staticmethod
    def 构建会话Where(过滤器列表:list)->谓词片段:
        '编译逻辑会话谓词'
        子句列表=[]
        参数列表=[]
        for 过滤器 in 过滤器列表:
            种类=过滤器.种类
            if 种类=='id':
                检索查询工具.追加列表(子句列表,参数列表,'session_id',过滤器.标识列表)
            elif 种类=='cwd':
                检索查询工具.追加可空列表(子句列表,参数列表,'cwd',过滤器.目录列表)
            elif 种类=='created-at':
                检索查询工具.追加区间(子句列表,参数列表,'created_at',过滤器.下界,过滤器.上界)
            elif 种类=='parent':
                检索查询工具.追加可空列表(子句列表,参数列表,'parent_session',过滤器.父标识列表)
            elif 种类=='availability':
                可用性=list(dict.fromkeys(过滤器.可用性列表))#去重且保住原顺序
                if len(可用性)==0:
                    子句列表.append('0')#SQL 里 0 恒为假
                elif len(可用性)==1:
                    可用性项=可用性[0]
                    if 可用性项=='live':
                        子句列表.append('live = 1')
                    elif 可用性项=='persisted':
                        子句列表.append('persisted = 1')
                    else:
                        raise 会话查询过滤非法(
                            '会话可用性过滤器含有未知值「'+str(可用性项)+'」',
                        )
            else:
                检索查询工具.未知过滤器(过滤器)
        检索查询工具.校验Fts5外层谓词数(len(子句列表))
        return 谓词片段(' AND '.join(子句列表),参数列表,len(子句列表))

    @staticmethod
    def 清洗Fts文本(文本:str)->str:
        '去掉保留标记碰撞'
        return 文本.replace('\0','\uFFFD').replace(FTS高亮开始,'\uFFFD').replace(FTS高亮结束,'\uFFFD')

    @staticmethod
    def 规范过滤器(过滤器列表:list)->list:
        '规范过滤器排序用于指纹'
        规范=[]
        for 过滤器 in 过滤器列表:
            字典=过滤器.转字典()
            if 'values' in 字典:
                字典['values']=sorted(字典['values'],key=比较可空键)
            规范.append(字典)
        return sorted(规范,key=过滤器指纹键)

    @staticmethod
    def 请求指纹(请求:会话检索请求|事件检索请求)->str:
        '生成游标绑定的稳定请求身份'
        if isinstance(请求,事件检索请求):
            return 紧凑json编码({
                'scope':'events','sessionId':请求.会话标识,
                'query':请求.查询文本,'filters':检索查询工具.规范过滤器(请求.过滤器),
                'limit':请求.页大小,
            },排序键=True)
        return 紧凑json编码({
            'scope':'sessions','query':请求.查询文本,
            'sessionFilters':检索查询工具.规范过滤器(请求.会话过滤器),
            'eventFilters':检索查询工具.规范过滤器(请求.事件过滤器),
            'limit':请求.页大小,
        },排序键=True)

    @staticmethod
    def 未知过滤器(过滤器:object):
        '未知过滤器种类'
        种类=过滤器.种类
        描述='"'+种类+'"' if isinstance(种类,str) else '（缺失）'
        raise 会话查询过滤非法(
            '会话过滤器含有未知种类 '+描述,
        )

def 过滤器指纹键(项:dict)->str:
    '过滤器稳定排序键'
    return 紧凑json编码(项,排序键=True)

def 比较可空键(可空项:object)->tuple:
    '可空字符串排序键：None 最小'
    return (可空项 is not None,可空项 if 可空项 is not None else '')


