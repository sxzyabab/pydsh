'模型参数模式、归一化与过滤器构造'
from __future__ import annotations
import re
from dataclasses import dataclass as 数据类
from datetime import datetime,timedelta,timezone#写死 ISO 解析；timezone 仅固定偏移
from zoneinfo import ZoneInfo
from ...会话检索.会话查询 import 会话查询文本非法,会话查询过滤非法

@数据类(frozen=True)
class 精确时间:
    '毫秒和亚毫秒余数'
    毫秒:int
    亚毫秒余数:str

会话搜索参数={
    'query':{'type':'string','required':True,'description':'对先前会话历史的字面全文查询。'},
    'session_ids':{'type':'array','items':{'type':'string'},'description':'可选，要包含的会话 id。'},
    'created_at_from':{'type':'string','description':'含端点的创建时间下界，带时区的 ISO 8601。'},
    'created_at_to':{'type':'string','description':'含端点的创建时间上界，带时区的 ISO 8601。'},
    'parent_session_ids':{'type':'array','items':{'type':'string'},'description':'可选，直接父会话 id。'},
    'include_root_sessions':{'type':'boolean','description':'在父会话筛选中包含没有父会话的会话。'},
    'availability':{'type':'array','items':{'type':'string','enum':['live','persisted']},'description':'至少要有一种选中的来源可用性。'},
    'event_seq_from':{'type':'integer','description':'含端点的事件序号下界。'},
    'event_seq_to':{'type':'integer','description':'含端点的事件序号上界。'},
    'event_time_from':{'type':'string','description':'含端点的事件时间下界，带时区的 ISO 8601。'},
    'event_time_to':{'type':'string','description':'含端点的事件时间上界，带时区的 ISO 8601。'},
    'event_types':{'type':'array','items':{'type':'string'},'description':'要包含的事件类型。'},
    'event_surfaces':{'type':'array','items':{'type':'string','enum':['current','shadowed','log-only']},'description':'要包含的事件表面。'},
}

事件搜索参数={
    'session_id':{'type':'string','description':'目标会话 id。省略表示当前会话。'},
    'query':{'type':'string','required':True,'description':'对目标会话的字面全文查询。'},
    'seq_from':{'type':'integer','description':'含端点的事件序号下界。'},
    'seq_to':{'type':'integer','description':'含端点的事件序号上界。'},
    'time_from':{'type':'string','description':'含端点的事件时间下界，带时区的 ISO 8601。'},
    'time_to':{'type':'string','description':'含端点的事件时间上界，带时区的 ISO 8601。'},
    'event_types':{'type':'array','items':{'type':'string'},'description':'要包含的事件类型。'},
    'surfaces':{'type':'array','items':{'type':'string','enum':['current','shadowed','log-only']},'description':'要包含的事件表面。'},
}

目标会话参数={'session_id':{'type':'string','description':'目标会话 id。省略表示当前会话。'}}
空白=re.compile(r'\s+',re.ASCII)
ISO时间戳=re.compile(r'^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:\.([0-9]+))?)?(Z|([+-])([0-9]{2}):([0-9]{2}))\Z',re.ASCII)

def 构建会话过滤器(参数:dict)->list:
    '从模型参数构建会话过滤器'
    过滤器列表=[]
    if 'session_ids' in 参数 and 参数['session_ids'] is not None:
        校验非空数组('session_ids',参数['session_ids'])
        过滤器列表.append({'kind':'id','values':参数['session_ids']})
    创建区间=时间戳区间('created_at',参数['created_at_from'] if 'created_at_from' in 参数 else None,参数['created_at_to'] if 'created_at_to' in 参数 else None)
    if 创建区间 is not None:
        过滤器列表.append({'kind':'created-at',**创建区间})
    if 'availability' in 参数 and 参数['availability'] is not None:
        校验非空数组('availability',参数['availability'])
        过滤器列表.append({'kind':'availability','values':参数['availability']})
    return 过滤器列表

def 物化父会话号列表(父会话号列表:list|None)->list|None:
    '物化并去重父会话 id'
    if 父会话号列表 is None:
        return None
    校验非空数组('parent_session_ids',父会话号列表)
    return list(dict.fromkeys(父会话号列表))

def 构建事件过滤器(输入:dict)->list:
    '从入参构建事件过滤器'
    过滤器列表=[]
    序号=序号区间(输入['seqFrom'] if 'seqFrom' in 输入 else None,输入['seqTo'] if 'seqTo' in 输入 else None)
    if ('from' in 序号) or ('to' in 序号):
        过滤器列表.append({'kind':'seq',**序号})
    时间=时间戳区间('time',输入['timeFrom'] if 'timeFrom' in 输入 else None,输入['timeTo'] if 'timeTo' in 输入 else None)
    if 时间 is not None:
        过滤器列表.append({'kind':'time',**时间})
    if 'eventTypes' in 输入 and 输入['eventTypes'] is not None:
        校验非空数组('event_types',输入['eventTypes'])
        过滤器列表.append({'kind':'type','values':输入['eventTypes']})
    if 'surfaces' in 输入 and 输入['surfaces'] is not None:
        校验非空数组('surfaces',输入['surfaces'])
        过滤器列表.append({'kind':'surface','values':输入['surfaces']})
    return 过滤器列表

def 规范化查询(查询文本:str)->str:
    '规范化查询文本'
    查询=空白.sub(' ',查询文本.strip(),count=0)
    if len(查询)==0:
        raise 会话查询文本非法('session-search query must contain non-whitespace text')
    if '\0' in 查询:
        raise 会话查询文本非法('session-search query must not contain NUL')
    return 查询

def 序号区间(下界:object,上界:object)->dict:
    '规范化序号区间'
    if 下界 is not None and (isinstance(下界,bool) or (not isinstance(下界,int)) or 下界<0):
        raise 会话查询过滤非法('sequence lower bound 必须是非负整数')
    if 上界 is not None and (isinstance(上界,bool) or (not isinstance(上界,int)) or 上界<0):
        raise 会话查询过滤非法('sequence upper bound 必须是非负整数')
    if 下界 is not None and 上界 is not None and 下界>上界:
        raise 非法区间('sequence','from 必须小于或等于 to')
    结果={}
    if 下界 is not None:
        结果['from']=下界
    if 上界 is not None:
        结果['to']=上界
    return 结果

def 时间戳区间(区间名:str,下界文本:object,上界文本:object)->dict|None:
    '解析 ISO 8601 时间区间'
    if 下界文本 is None and 上界文本 is None:
        return None
    下界=None if 下界文本 is None else 解析iso时间戳(区间名+'_from',下界文本)
    上界=None if 上界文本 is None else 解析iso时间戳(区间名+'_to',上界文本)
    if 下界 is not None and 上界 is not None and 比较时间戳(下界,上界)>0:
        raise 非法区间(区间名,'from 必须小于或等于 to')
    结果={}
    if 下界 is not None:
        结果['from']=时间戳下界(下界)
    if 上界 is not None:
        结果['to']=时间戳上界(上界)
    return 结果

def 解析iso时间戳(区间名:str,时间文本:str)->精确时间:
    '解析带时区 ISO 8601 时间；格式在翻译时写死，不用 fromisoformat'
    #正则不中就是非法形态
    匹配=ISO时间戳.match(时间文本)
    if 匹配 is None:
        raise 非法区间(区间名,'必须是带 Z 或数字偏移的 ISO 8601 时间戳')
    #按捕获组建时刻；Z 用 UTC，否则用固定偏移
    try:
        年份=int(匹配.group(1))
        月份=int(匹配.group(2))
        日期=int(匹配.group(3))
        小时=int(匹配.group(4))
        分钟=int(匹配.group(5))
        秒数=int(匹配.group(6)) if 匹配.group(6) is not None else 0
        小数=匹配.group(7) if 匹配.group(7) is not None else ''
        微秒文本=(小数+'000000')[:6]
        微秒=int(微秒文本) if 微秒文本!='' else 0
        if 匹配.group(8)=='Z':
            时区=ZoneInfo('UTC')
        else:
            符号=匹配.group(9)
            偏时=int(匹配.group(10))
            偏分=int(匹配.group(11))
            偏移=timedelta(hours=偏时,minutes=偏分)
            if 符号=='-':
                偏移=-偏移
            时区=timezone(偏移)
        时刻=datetime(年份,月份,日期,小时,分钟,秒数,微秒,tzinfo=时区)
    except ValueError:
        raise 非法区间(区间名,'必须是合法的 ISO 8601 时间戳')
    #毫秒取整，亚毫秒余数单独留下给比较
    毫秒=int(时刻.timestamp()*1000)
    余数=小数[3:].rstrip('0') if len(小数)>3 else ''
    return 精确时间(毫秒,余数)

def 比较时间戳(左:精确时间,右:精确时间)->int:
    '比较两份精确时间'
    if 左.毫秒!=右.毫秒:
        return (左.毫秒>右.毫秒)-(左.毫秒<右.毫秒)
    长度=max(len(左.亚毫秒余数),len(右.亚毫秒余数))
    for 下标 in range(长度):
        左位=左.亚毫秒余数[下标] if 下标<len(左.亚毫秒余数) else '0'
        右位=右.亚毫秒余数[下标] if 下标<len(右.亚毫秒余数) else '0'
        if 左位!=右位:
            return (左位>右位)-(左位<右位)
    return 0

def 时间戳下界(时间戳:精确时间)->int:
    '闭区间下界毫秒'
    return 时间戳.毫秒 if 时间戳.亚毫秒余数=='' else 时间戳.毫秒+1

def 时间戳上界(时间戳:精确时间)->int:
    '闭区间上界毫秒'
    return 时间戳.毫秒

def 非法区间(区间名:str,细节:str)->object:
    '包装区间错误'
    return 会话查询过滤非法('session '+区间名+' range '+细节)

def 校验非空数组(字段名:str,数组项:object):
    '校验非空数组'
    if not isinstance(数组项,list) or len(数组项)==0:
        raise 会话查询过滤非法(字段名+' must contain at least one value when supplied')
