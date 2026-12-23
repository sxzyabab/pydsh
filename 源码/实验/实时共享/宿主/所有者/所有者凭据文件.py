'放在状态文件旁边、只绑一个中继地址的所有者凭据'
from __future__ import annotations
import json
import os
import datetime
from .....工具.时间 import 毫秒转Z结尾文本
from ..线路json import 解码base64网址
__all__=['所有者凭据','读取所有者凭据','保存所有者凭据','解码所有者凭据','报告的凭据到期','所有者凭据状态']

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

def 读取所有者凭据(文件:str)->所有者凭据|None:
    '文件不在或坏了就当作还没有凭据'
    try:
        with open(文件,'r',encoding='utf-8') as 句柄:
            原文=句柄.read()
    except OSError:
        return None
    try:
        解析=json.loads(原文)
    except ValueError:
        return None
    if not isinstance(解析,dict):
        return None
    if not isinstance(解析.get('relay'),str) or 解析['relay']=='' or not isinstance(解析.get('credential'),str) or 解析['credential']=='':
        return None
    return 所有者凭据(
        解析['relay'],解析['credential'],
        解析['expiresAt'] if isinstance(解析.get('expiresAt'),str) else None,
        解析['displayName'] if isinstance(解析.get('displayName'),str) else None,
        解析['subjectId'] if isinstance(解析.get('subjectId'),str) else None,
        解析['avatarUrl'] if isinstance(解析.get('avatarUrl'),str) and 解析['avatarUrl']!='' else None,
    )

def 保存所有者凭据(文件:str,凭据:所有者凭据):
    '先写临时文件再换名。目录按所有者权限建'
    os.makedirs(os.path.dirname(文件),exist_ok=True)
    临时=文件+'.tmp'
    内容=json.dumps(凭据.转字典(),ensure_ascii=False,indent=2)
    描述符=os.open(临时,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600)
    try:
        os.write(描述符,内容.encode('utf-8'))
    finally:
        os.close(描述符)
    os.replace(临时,文件)

def 解码所有者凭据(凭据:str)->dict|None:
    '只解载荷，不验签名。这些事实不能单独授权'
    分隔点=凭据.rfind('.')
    if 分隔点<=0:
        return None
    try:
        载荷=json.loads(解码base64网址(凭据[:分隔点]).decode('utf-8'))
    except (ValueError,UnicodeError):
        return None
    if not isinstance(载荷,dict):
        return None
    结果={}
    到期=载荷.get('expiresAt')
    if isinstance(到期,(int,float)) and not isinstance(到期,bool):
        结果['expiresAt']=毫秒转Z结尾文本(到期)
    if isinstance(载荷.get('displayName'),str) and 载荷['displayName']!='':
        结果['displayName']=载荷['displayName']
    if isinstance(载荷.get('subjectId'),str) and 载荷['subjectId']!='':
        结果['subjectId']=载荷['subjectId']
    if isinstance(载荷.get('avatarUrl'),str) and 载荷['avatarUrl']!='':
        结果['avatarUrl']=载荷['avatarUrl']
    return 结果

def 报告的凭据到期(报告:object)->str|None:
    '中继这次回答的期限。读不了就没有'
    if not isinstance(报告,str) or 报告=='':
        return None
    毫秒=解析时刻(报告)
    if 毫秒 is None:
        return None
    return 毫秒转Z结尾文本(毫秒)

def 所有者凭据状态(已存:所有者凭据|None,中继:str,现在:int|float)->str:
    '这份凭据对这个地址是已验证、过期，还是根本不是这一份'
    if 已存 is None or 已存.中继!=中继:
        return 'unverified'
    if 已存.到期 is None:
        return 'verified'
    到期=解析时刻(已存.到期)
    if 到期 is not None and 到期>现在:
        return 'verified'
    return 'expired'
