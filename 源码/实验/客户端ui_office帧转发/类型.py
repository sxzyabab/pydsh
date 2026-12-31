'''Office 预览的取值：原生格式、格式路由与预览会话。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['原生格式表','格式路由','预览会话','预览失败','预览配置']

原生格式表=('docx','xlsx','pptx')#支持原生只读预览的格式


@数据类(frozen=True)
class 预览配置:
    '预览的空闲时限与重连延迟'
    空闲时限毫秒:int=120000
    重连延迟毫秒:int=1000


@数据类(frozen=True)
class 格式路由:
    '一份文档该走原生预览还是回退'
    方式:str#native 或 fallback
    扩展:str
    回退:str|None=None#table 或 pdf
    原因:str|None=None


@数据类(frozen=True)
class 预览失败:
    '一次预览失败'
    码:str
    细节:str|None=None

    def 转字典(自身)->dict:
        '写成线协议字典'
        结果={'code':自身.码}
        if 自身.细节 is not None:
            结果['detail']=自身.细节
        return 结果


@数据类(frozen=True)
class 预览会话:
    '一份文档的预览会话'
    标识:str
    路径:str
    方式:str#native 或 fallback
    接收标识:str|None=None
    回退:str|None=None
    失败:预览失败|None=None

    def 转字典(自身)->dict:
        '写成线协议字典。缺席字段不写键'
        结果={'id':自身.标识,'path':自身.路径,'mode':自身.方式}
        if 自身.接收标识 is not None:
            结果['rx']=自身.接收标识
        if 自身.回退 is not None:
            结果['fallback']=自身.回退
        if 自身.失败 is not None:
            结果['failure']=自身.失败.转字典()
        return 结果
