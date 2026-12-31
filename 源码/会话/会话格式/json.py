'耐久会话格式 JSON 边界上的字段要求与无损快照'
from __future__ import annotations
lazy import re
lazy from ...基础设施.通用工具 import 是否整值数
lazy from ...工具.值 import json值工具
lazy from .异常 import 会话格式错误

十进制序号模式=re.compile(r'0|[1-9]\d*',re.ASCII)#消息 id 与未启动文本里表示事件序号的规范十进制写法

class 会话格式json工具:
    '围绕耐久会话格式 JSON 字段要求与无损快照的操作'

    @staticmethod
    def 是否会话格式json对象(值:object)->bool:
        '测试值是否为非 null、非数组对象'
        return isinstance(值,dict)

    @staticmethod
    def 会话格式计数(值:object,标签:str)->int:
        '要求外来 JSON 的非负整数'
        if not 是否整值数(值) or 值<0:
            raise 会话格式错误(标签+' 必须是非负整数')
        return int(值)

    @staticmethod
    def 会话格式整数(值:object,标签:str)->int:
        '要求外来 JSON 的整数'
        if not 是否整值数(值):
            raise 会话格式错误(标签+' 必须是整数')
        return int(值)

    @staticmethod
    def 会话格式版本(值:object,标签:str='会话格式版本')->int:
        '要求非负整数格式版本'
        return 会话格式json工具.会话格式计数(值,标签)

    @staticmethod
    def 检查会话格式版本(头值:object)->int:
        '仅读取方向分发所需的版本'
        if not 会话格式json工具.是否会话格式json对象(头值):
            raise 会话格式错误('会话头必须是 JSON 对象')
        return 会话格式json工具.会话格式版本(头值['version'])

    @staticmethod
    def 要求对象(待验值:object,主语:str)->dict:
        '要求值为对象并交回同一个对象'
        if not 会话格式json工具.是否会话格式json对象(待验值):
            raise 会话格式错误(主语+' 必须是对象')
        return 待验值

    @staticmethod
    def 要求字符串(待验值:object,主语:str,非空:bool=False)->str:
        '要求值为字符串，可按需要求非空'
        if not isinstance(待验值,str) or (非空 and len(待验值)==0):
            raise 会话格式错误(主语+' 必须是字符串'+('且非空' if 非空 else ''))
        return 待验值

    @staticmethod
    def 要求数组(待验值:object,主语:str)->list:
        '要求值为数组'
        if not isinstance(待验值,list):
            raise 会话格式错误(主语+' 必须是数组')
        return 待验值

    @staticmethod
    def 要求正计数(待验值:object,主语:str):
        '要求值为正计数；零不算正数'
        if 会话格式json工具.会话格式计数(待验值,主语)==0:
            raise 会话格式错误(主语+' 必须为正')

    @staticmethod
    def 要求更早序号(待验值:object,序号:int,主语:str)->int:
        '要求引用严格早于给定序号的事件'
        坐标=会话格式json工具.会话格式计数(待验值,主语)
        if 坐标>=序号:
            raise 会话格式错误(主语+' 必须指向更早的事件')
        return 坐标

    @staticmethod
    def 要求精确键(记录:dict,必填:tuple,可选:tuple,标签:str):
        '要求恰好含必填键，且无意外键'
        允许=set(必填)|set(可选)
        for 键名 in 必填:
            if 键名 not in 记录:
                raise 会话格式错误(f'{标签} 缺少 {键名}')
        for 键名 in 记录.keys():
            if 键名 not in 允许:
                raise 会话格式错误(f'{标签} 含有意外字段 {键名}')

    @staticmethod
    def 快照会话格式json(值:object,标签:str='会话值')->object:
        '分离调用方提供的无损 JSON 值'
        try:
            快照=json值工具.快照json值(值)
        except ValueError:
            raise 会话格式错误(标签+' 不是无损 JSON') from None
        return 快照

    @staticmethod
    def 快照会话格式头(会话头:object,标签:str='会话头')->dict:
        '快照一个逻辑头且不检查事件体'
        快照=会话格式json工具.快照会话格式json(会话头,标签)
        if not 会话格式json工具.是否会话格式json对象(快照):
            raise 会话格式错误(标签+' 必须是 JSON 对象')
        会话格式json工具.检查会话格式版本(快照)
        if 'id' not in 快照 or not isinstance(快照['id'],str):
            raise 会话格式错误(标签+' 的 id 必须是字符串')
        会话格式json工具.会话格式计数(快照['createdAt'],标签+' createdAt')
        if 'isSeeded' not in 快照 or not isinstance(快照['isSeeded'],bool):
            raise 会话格式错误(标签+' 的 isSeeded 必须是布尔')
        会话格式json工具.会话格式计数(快照['delegationDepth'],标签+' delegationDepth')
        return 快照

def 快照会话格式产物(产物:object,标签:str='会话产物')->dict:
    '快照一份完整产物并校验其共享坐标'
    #先快照，再确认头、继承数和事件数组
    快照=会话格式json工具.快照会话格式json(产物,标签)
    if not 会话格式json工具.是否会话格式json对象(快照):
        raise 会话格式错误(标签+' 必须是 JSON 对象')
    会话头=快照['header']
    继承事件数=快照['inheritedEventCount']
    事件列表=快照['events']
    if not 会话格式json工具.是否会话格式json对象(会话头):
        raise 会话格式错误(标签+' 的 header 必须是 JSON 对象')
    会话格式json工具.检查会话格式版本(会话头)
    会话格式json工具.会话格式计数(继承事件数,标签+' inheritedEventCount')
    if not isinstance(事件列表,list):
        raise 会话格式错误(标签+' 的 events 必须是数组')

    #每条事件的 seq 必须稠密，并带上 type、time 与 data
    for 下标 in range(len(事件列表)):
        事件=事件列表[下标]
        if not 会话格式json工具.是否会话格式json对象(事件):
            raise 会话格式错误(f'{标签} 的事件 {下标} 必须是 JSON 对象')
        序号=事件['seq'] if 'seq' in 事件 else None
        if 序号!=下标:
            raise 会话格式错误(f'{标签} 的事件 {下标} 的 seq 不稠密：{序号}')
        类型=事件['type'] if 'type' in 事件 else None
        if not isinstance(类型,str) or len(类型)==0:
            raise 会话格式错误(f'{标签} 的事件 {下标} 的 type 必须是非空字符串')
        会话格式json工具.会话格式整数(事件['time'],f'{标签} event {下标} time')
        if 'data' not in 事件:
            raise 会话格式错误(f'{标签} 的事件 {下标} 缺少 data')

    #继承数不能超过事件条数
    if int(继承事件数)>len(事件列表):
        raise 会话格式错误(标签+' 的 inheritedEventCount 超过事件数')
    return 快照
