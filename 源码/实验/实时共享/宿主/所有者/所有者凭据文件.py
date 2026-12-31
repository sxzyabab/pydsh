'放在状态文件旁边、只绑一个中继地址的所有者凭据'
from __future__ import annotations
lazy import json
lazy import datetime
lazy from .....工具.原子写入 import 原子发布工具,耐久档_完整
__all__=['所有者凭据','所有者凭据工具']

class 所有者凭据:
    '一份绑在某个中继上的所有者凭据'
    def __init__(自身,中继:str,凭据:str,到期:str|None=None,显示名:str|None=None,主体:str|None=None,头像:str|None=None):
        '到期、显示名、主体、头像缺席时留空'
        自身.中继=中继
        自身.凭据=凭据
        自身.到期=到期
        自身.显示名=显示名
        自身.主体=主体
        自身.头像=头像

    def 转字典(自身)->dict:
        '落盘仍按线协议键'
        结果={'relay':自身.中继,'credential':自身.凭据}
        if 自身.到期 is not None:
            结果['expiresAt']=自身.到期
        if 自身.显示名 is not None:
            结果['displayName']=自身.显示名
        if 自身.主体 is not None:
            结果['subjectId']=自身.主体
        if 自身.头像 is not None:
            结果['avatarUrl']=自身.头像
        return 结果

    def 换到期(自身,到期:str|None)->所有者凭据:
        '只改期限，其它字段照旧'
        return 所有者凭据(自身.中继,自身.凭据,到期,自身.显示名,自身.主体,自身.头像)

class 所有者凭据工具:
    '所有者凭据的时刻解析、落盘与状态判定'
    @staticmethod
    def 解析时刻(文本:object)->float|None:
        '解析不了就没有毫秒'
        if not isinstance(文本,str):
            return None
        试文本=文本[:-1]+'+00:00' if 文本.endswith('Z') else 文本
        try:
            时刻=datetime.datetime.fromisoformat(试文本)
        except ValueError:
            return None
        if 时刻.tzinfo is None:
            时刻=时刻.replace(tzinfo=datetime.timezone.utc)
        return 时刻.timestamp()*1000

    @staticmethod
    def 保存所有者凭据(文件:str,凭据:所有者凭据):
        '先写临时文件再换名'
        内容=json.dumps(凭据.转字典(),ensure_ascii=False,indent=2)
        原子发布工具.发布(文件,内容,耐久档_完整)

    @staticmethod
    def 所有者凭据状态(已存:所有者凭据|None,中继:str,现在:int|float)->str:
        '这份凭据对这个地址是已验证、过期，还是根本不是这一份'
        if 已存 is None or 已存.中继!=中继:
            return 'unverified'
        if 已存.到期 is None:
            return 'verified'
        到期=所有者凭据工具.解析时刻(已存.到期)
        if 到期 is not None and 到期>现在:
            return 'verified'
        return 'expired'
