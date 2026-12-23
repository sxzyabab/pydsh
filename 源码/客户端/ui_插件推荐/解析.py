'插件提案详情与已记录数据的校验'
from __future__ import annotations

__all__=['解析详情','解析数据']


def 解析详情(详情值:object)->dict|None:
    '提案里必须有插件名'
    if not isinstance(详情值,dict) or not isinstance(详情值.get('name'),str):
        return None
    return 详情值


def 解析数据(结果值:object)->dict:
    '已记录的应用结果和错误码。坏数据当空'
    if not isinstance(结果值,dict):
        return {}
    if 'application' in 结果值 and 结果值['application'] is not None and 结果值['application']!='restart-required':
        return {}
    if 'errorCode' in 结果值 and 结果值['errorCode'] is not None and not isinstance(结果值['errorCode'],str):
        return {}
    return 结果值
