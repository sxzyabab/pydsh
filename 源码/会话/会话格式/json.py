'耐久会话格式 JSON 边界校验与快照'
import math#负零与有限数
from ...基础设施.通用工具 import 最大安全整数
from ...工具.值 import 快照json值
from .异常 import 会话格式错误

def 是否负零(值):
    '值为 IEEE 负零时为真'
    if not isinstance(值,float):
        return False
    return 值==0.0 and math.copysign(1.0,值)<0#符号为负的零

def 是否会话格式json对象(值):
    '测试值是否为非 null、非数组对象'
    return isinstance(值,dict)

def 会话格式计数(值,标签):
    '要求非负外来安全整数且排除 JSON 不稳定的负零'
    if isinstance(值,bool):#布尔不是整数
        raise 会话格式错误(标签+' 必须是非负安全整数')
    if isinstance(值,int):
        合法=abs(值)<=最大安全整数
    elif isinstance(值,float) and math.isfinite(值) and 值==int(值):#整值浮点
        合法=abs(值)<=最大安全整数
    else:
        合法=False
    if (not 合法) or 值<0 or 是否负零(值):
        raise 会话格式错误(标签+' 必须是非负安全整数')
    return int(值)

def 会话格式安全整数(值,标签):
    '要求外来安全整数且排除 JSON 不稳定的负零'
    if isinstance(值,bool):#布尔不是整数
        raise 会话格式错误(标签+' 必须是安全整数')
    if isinstance(值,int):
        合法=abs(值)<=最大安全整数
    elif isinstance(值,float) and math.isfinite(值) and 值==int(值):#整值浮点
        合法=abs(值)<=最大安全整数
    else:
        合法=False
    if (not 合法) or 是否负零(值):
        raise 会话格式错误(标签+' 必须是安全整数')
    return int(值)

def 会话格式版本(值,标签='会话格式版本'):
    '要求非负整数格式版本'
    return 会话格式计数(值,标签)

def 检查会话格式版本(头值):
    '仅读取方向分发所需的版本'
    if not 是否会话格式json对象(头值):
        raise 会话格式错误('会话头必须是 JSON 对象')
    return 会话格式版本(头值['version'])

def 快照会话格式json(值,标签='会话值'):
    '分离调用方提供的无损 JSON 值'
    try:
        快照=快照json值(值)
    except ValueError:
        raise 会话格式错误(标签+' 不是无损 JSON') from None
    return 快照

def 快照会话格式产物(产物,标签='会话产物'):
    '快照一份完整产物并校验其共享坐标'
    #先快照，再确认头、继承数和事件数组
    快照=快照会话格式json(产物,标签)
    if not 是否会话格式json对象(快照):
        raise 会话格式错误(标签+' 必须是 JSON 对象')
    会话头=快照['header']
    继承事件数=快照['inheritedEventCount']
    事件列表=快照['events']
    if not 是否会话格式json对象(会话头):
        raise 会话格式错误(标签+' 的 header 必须是 JSON 对象')
    检查会话格式版本(会话头)
    会话格式计数(继承事件数,标签+' inheritedEventCount')
    if not isinstance(事件列表,list):
        raise 会话格式错误(标签+' 的 events 必须是数组')

    #每条事件的 seq 必须稠密，并带上 type、time 与 data
    for 下标 in range(len(事件列表)):
        事件=事件列表[下标]
        if not 是否会话格式json对象(事件):
            raise 会话格式错误(标签+' 的事件 '+str(下标)+' 必须是 JSON 对象')
        if 事件['seq']!=下标:
            序号=事件['seq'] if 'seq' in 事件 else None
            raise 会话格式错误(标签+' 的事件 '+str(下标)+' 的 seq 不稠密：'+str(序号))
        if 'type' not in 事件:
            raise 会话格式错误(标签+' 的事件 '+str(下标)+' 的 type 必须是非空字符串')
        类型=事件['type']
        if not isinstance(类型,str) or len(类型)==0:
            raise 会话格式错误(标签+' 的事件 '+str(下标)+' 的 type 必须是非空字符串')
        会话格式安全整数(事件['time'],标签+' event '+str(下标)+' time')
        if 'data' not in 事件:
            raise 会话格式错误(标签+' 的事件 '+str(下标)+' 缺少 data')

    #继承数不能超过事件条数
    if int(继承事件数)>len(事件列表):
        raise 会话格式错误(标签+' 的 inheritedEventCount 超过事件数')
    return 快照

def 快照会话格式头(会话头,标签='会话头'):
    '快照一个逻辑头且不检查事件体'
    快照=快照会话格式json(会话头,标签)
    if not 是否会话格式json对象(快照):
        raise 会话格式错误(标签+' 必须是 JSON 对象')
    检查会话格式版本(快照)
    if 'id' not in 快照 or not isinstance(快照['id'],str):
        raise 会话格式错误(标签+' 的 id 必须是字符串')
    会话格式计数(快照['createdAt'],标签+' createdAt')
    if 'isSeeded' not in 快照 or not isinstance(快照['isSeeded'],bool):
        raise 会话格式错误(标签+' 的 isSeeded 必须是布尔')
    会话格式计数(快照['delegationDepth'],标签+' delegationDepth')
    return 快照
