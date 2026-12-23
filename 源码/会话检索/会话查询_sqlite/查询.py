'请求归一化、参数化谓词与结果呈现'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import re
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import utf8字节数
from ..会话查询 import 会话查询过滤非法,会话查询文本非法,会话查询游标非法,会话查询上限非法
from ..会话查询 import 查询过滤
if 仅类型检查:
    from .检索数据 import 检索配置
__all__=[
    'FTS高亮开始','FTS高亮结束',
    'SQLITE最大页限制','SQLITE可移植变量上限','SQLITE_FTS5外层谓词上限',
    '校验可移植绑定数','校验Fts5外层谓词数',
    '会话检索请求','事件检索请求',
    '归一化会话请求','归一化事件请求',
    '构建会话Where','构建事件Where',
    '引用Fts数据','清洗Fts文本',
    '请求指纹','生成摘要',
]

FTS高亮开始='\uFDD0'#FTS5 highlight 前插标记
FTS高亮结束='\uFDD1'#FTS5 highlight 后插标记
SQLITE最大页限制=2**63-1#SQLite 有符号 64 位整数上限
SQLITE可移植变量上限=32766
SQLITE_FTS5外层谓词上限=14
空白=re.compile(r'\s+',re.ASCII)
单空白=re.compile(r'\s',re.ASCII)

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
class 清洗文本:
    '去掉高亮标记后的文本，以及首个匹配的字节起点'
    文本:str
    匹配起点:int

@数据类(frozen=True)
class 事件检索请求:
    '单会话事件检索的归一化请求；游标为 None 表示首页'
    会话标识:str
    查询文本:str
    过滤器:list
    页大小:int
    游标:str=None

def 校验可移植绑定数(计数:int):
    '拒绝超出可移植绑定上限'
    if 计数>SQLITE可移植变量上限:
        raise 会话查询过滤非法(
            'session-search 请求超过 SQLite 可移植的 '+str(SQLITE可移植变量上限)+' 个变量上限；请减少过滤值',
        )

def 校验Fts5外层谓词数(计数:int):
    '拒绝超出 FTS5 外层谓词预算'
    if 计数>SQLITE_FTS5外层谓词上限:
        raise 会话查询过滤非法(
            'session-search 请求超过 SQLite FTS5 支持的外层谓词预算 '+str(SQLITE_FTS5外层谓词上限)+'；请减少过滤器',
        )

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
    return 清洗Fts文本(查询)

def 物化游标(游标:object)->str|None:
    '物化可选游标'
    if 游标 is None:
        return None
    if not isinstance(游标,str):
        raise 会话查询游标非法('session-search 游标必须是文本')
    return 游标

def 归一化限制(请求限制:object,限制:检索配置)->int:
    '归一化页大小'
    限制值=限制.默认页限制 if 请求限制 is None else 请求限制
    最大限制=min(限制.最大页限制,SQLITE最大页限制)
    if isinstance(限制值,bool) or (not isinstance(限制值,int)) or 限制值<1 or 限制值>最大限制:
        raise 会话查询上限非法(
            'session-search 的 limit 必须是 1 到 '+str(最大限制)+' 的整数',
        )
    return 限制值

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

def 归一化会话请求(请求:dict,限制:检索配置)->会话检索请求:
    '校验并规范化跨会话请求'
    会话过滤器=查询过滤.物化会话过滤器(请求['sessionFilters'] if 'sessionFilters' in 请求 and 请求['sessionFilters'] is not None else [])
    事件过滤器=物化元数据过滤器(请求['eventFilters'] if 'eventFilters' in 请求 and 请求['eventFilters'] is not None else [])
    return 会话检索请求(
        查询文本=归一化查询(请求['query']),
        会话过滤器=会话过滤器,
        事件过滤器=事件过滤器,
        页大小=归一化限制(请求['limit'] if 'limit' in 请求 else None,限制),
        游标=物化游标(请求['cursor'] if 'cursor' in 请求 else None),
    )

def 归一化事件请求(请求:dict,限制:检索配置)->事件检索请求:
    '校验并规范化单会话请求'
    if 'sessionId' not in 请求 or not isinstance(请求['sessionId'],str):
        raise 会话查询过滤非法('session-search 的会话 id 必须是文本')
    return 事件检索请求(
        会话标识=请求['sessionId'],
        查询文本=归一化查询(请求['query']),
        过滤器=物化元数据过滤器(请求['filters'] if 'filters' in 请求 and 请求['filters'] is not None else []),
        页大小=归一化限制(请求['limit'] if 'limit' in 请求 else None,限制),
        游标=物化游标(请求['cursor'] if 'cursor' in 请求 else None),
    )

def 追加列表绑定(参数列表:list,绑定项列表:tuple|list)->str:
    '追加 IN 列表绑定并返回占位符串'
    校验可移植绑定数(len(参数列表)+len(绑定项列表))
    for 绑定项 in 绑定项列表:
        参数列表.append(绑定项)
    return ','.join(['?']*len(绑定项列表))

def 追加列表(子句列表:list,参数列表:list,列:str,绑定项列表:tuple|list):
    '追加等值 IN 子句'
    if len(绑定项列表)==0:
        子句列表.append('0')#SQL 里 0 恒为假
        return
    子句列表.append(列+' IN ('+追加列表绑定(参数列表,绑定项列表)+')')

def 追加可空列表(子句列表:list,参数列表:list,列:str,绑定项列表:tuple|list):
    '追加可空 IN 子句'
    if len(绑定项列表)==0:
        子句列表.append('0')#SQL 里 0 恒为假
        return
    具体=[绑定项 for 绑定项 in 绑定项列表 if 绑定项 is not None]
    部分=[]
    if len(具体)>0:
        部分.append(列+' IN ('+追加列表绑定(参数列表,具体)+')')
    if None in 绑定项列表:
        部分.append(列+' IS NULL')
    子句列表.append('('+' OR '.join(部分)+')')

def 追加区间(子句列表:list,参数列表:list,列:str,起点:object,终点:object):
    '追加数值区间子句'
    if 起点 is not None:
        校验可移植绑定数(len(参数列表)+1)
        子句列表.append('CAST('+列+' AS INTEGER) >= ?')
        参数列表.append(起点)
    if 终点 is not None:
        校验可移植绑定数(len(参数列表)+1)
        子句列表.append('CAST('+列+' AS INTEGER) <= ?')
        参数列表.append(终点)

def 构建会话Where(过滤器列表:list)->谓词片段:
    '编译逻辑会话谓词'
    子句列表=[]
    参数列表=[]
    for 过滤器 in 过滤器列表:
        种类=过滤器.种类
        if 种类=='id':
            追加列表(子句列表,参数列表,'session_id',过滤器.标识列表)
        elif 种类=='cwd':
            追加可空列表(子句列表,参数列表,'cwd',过滤器.目录列表)
        elif 种类=='created-at':
            追加区间(子句列表,参数列表,'created_at',过滤器.下界,过滤器.上界)
        elif 种类=='parent':
            追加可空列表(子句列表,参数列表,'parent_session',过滤器.父标识列表)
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
                    未知可用性(可用性项)
        else:
            未知过滤器(过滤器)
    校验Fts5外层谓词数(len(子句列表))
    return 谓词片段(' AND '.join(子句列表),参数列表,len(子句列表))

def 构建事件Where(过滤器列表:list)->谓词片段:
    '编译事件元数据谓词'
    子句列表=[]
    参数列表=[]
    for 过滤器 in 过滤器列表:
        种类=过滤器.种类
        if 种类=='seq':
            追加区间(子句列表,参数列表,'seq',过滤器.下界,过滤器.上界)
        elif 种类=='time':
            追加区间(子句列表,参数列表,'time',过滤器.下界,过滤器.上界)
        elif 种类=='type':
            追加列表(子句列表,参数列表,'type',过滤器.类型列表)
        elif 种类=='surface':
            追加列表(子句列表,参数列表,'surface',过滤器.面位置列表)
        else:
            未知过滤器(过滤器)
    校验Fts5外层谓词数(len(子句列表))
    return 谓词片段(' AND '.join(子句列表),参数列表,len(子句列表))

def 引用Fts数据(查询:str)->str:
    '把调用方文本引用成单个 FTS5 短语'
    return '"'+查询.replace(chr(34),chr(34)+chr(34))+'"'

def 清洗Fts文本(文本:str)->str:
    '去掉保留标记碰撞'
    return 文本.replace('\0','\uFFFD').replace(FTS高亮开始,'\uFFFD').replace(FTS高亮结束,'\uFFFD')

def 过滤器指纹键(项:dict)->str:
    '过滤器稳定排序键'
    return 紧凑json编码(项,排序键=True)

def 规范过滤器(过滤器列表:list)->list:
    '规范过滤器排序用于指纹'
    规范=[]
    for 过滤器 in 过滤器列表:
        字典=过滤器.转字典()
        if 'values' in 字典:
            字典['values']=sorted(字典['values'],key=比较可空键)
        规范.append(字典)
    return sorted(规范,key=过滤器指纹键)

def 比较可空键(可空项:object)->tuple:
    '可空字符串排序键：None 最小'
    return (可空项 is not None,可空项 if 可空项 is not None else '')

def 请求指纹(请求:会话检索请求|事件检索请求)->str:
    '生成游标绑定的稳定请求身份'
    if isinstance(请求,事件检索请求):
        return 紧凑json编码({
            'scope':'events','sessionId':请求.会话标识,
            'query':请求.查询文本,'filters':规范过滤器(请求.过滤器),
            'limit':请求.页大小,
        },排序键=True)
    return 紧凑json编码({
        'scope':'sessions','query':请求.查询文本,
        'sessionFilters':规范过滤器(请求.会话过滤器),
        'eventFilters':规范过滤器(请求.事件过滤器),
        'limit':请求.页大小,
    },排序键=True)

def 规范化标记文本(标记文本:str)->清洗文本:
    '去掉 FTS 标记并折叠空白'
    字符列表=[]
    匹配起点=None
    for 字符 in 标记文本:
        if 字符==FTS高亮开始:
            if 匹配起点 is None:
                匹配起点=utf8字节数(''.join(字符列表))
            continue
        if 字符==FTS高亮结束:
            continue
        if 单空白.match(字符) is not None:
            if len(字符列表)>0 and 字符列表[-1]!=' ':
                字符列表.append(' ')
        else:
            字符列表.append(字符)
    if len(字符列表)>0 and 字符列表[-1]==' ':
        字符列表.pop()
    文本=''.join(字符列表)
    return 清洗文本(文本,匹配起点 if 匹配起点 is not None else 0)

def 按字节截取(文本:str,起点字节:int,长度字节:int)->str:
    '按 UTF-8 字节窗口截取，切点落在字符边界'
    用过字节=0
    跳过=0
    输出=''
    for 字符 in 文本:
        宽=utf8字节数(字符)
        if 跳过+宽<=起点字节:
            跳过+=宽
            continue
        if 用过字节+宽>长度字节:
            break
        输出+=字符
        用过字节+=宽
    return 输出

def 生成摘要(标记文本:str,最大字节:int)->str:
    '生成不超过最大 UTF-8 字节的摘要'
    清洗=规范化标记文本(标记文本)
    干净文本=清洗.文本
    匹配起点=清洗.匹配起点
    总字节=utf8字节数(干净文本)
    if 总字节<=最大字节:
        return 干净文本
    if 最大字节==1:
        return '…'
    省略=utf8字节数('…')
    匹配索引=min(匹配起点,max(0,总字节-1))
    起点=max(0,匹配索引-最大字节//3)
    前缀='…' if 起点>0 else ''
    后缀='…'
    内容长度=最大字节-utf8字节数(前缀)-utf8字节数(后缀)
    if 内容长度<1:
        起点=匹配索引
        后缀=''
        内容长度=最大字节-utf8字节数(前缀)
    elif 匹配索引>=起点+内容长度:
        起点=匹配索引-内容长度+1
    终点=min(总字节,起点+内容长度)
    if 终点==总字节:
        后缀=''
        内容长度=最大字节-utf8字节数(前缀)
        起点=max(0,终点-内容长度)
        终点=min(总字节,起点+内容长度)
    return 前缀+按字节截取(干净文本,起点,终点-起点)+后缀

def 未知可用性(可用性项:object):
    '未知可用性值'
    raise 会话查询过滤非法(
        '会话可用性过滤器含有未知值「'+str(可用性项)+'」',
    )

def 未知过滤器(过滤器:object):
    '未知过滤器种类'
    种类=过滤器.种类
    描述='"'+种类+'"' if isinstance(种类,str) else '（缺失）'
    raise 会话查询过滤非法(
        '会话过滤器含有未知种类 '+描述,
    )
