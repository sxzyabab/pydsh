'把 HTTP 与带内 Messages 错误归一成提供方中立失败'
from __future__ import annotations
lazy import math,re,time
lazy from ...llm import (
    语言模型错误,
    异常工具,
    配额耗尽,
    配额耗尽码,
)
lazy from ...llm import 标识构造工具

__all__=['提供方错误工具']

数字延迟=re.compile(r'^\d+(?:\.\d+)?$',re.ASCII)

class 提供方错误工具:
    '提供方错误信封的读取与分类'
    @staticmethod
    def 详情(原始:object)->str:
        '只读 Files 有界恢复用到的提供方错误字段'
        错误=原始['error'] if isinstance(原始,dict) and 'error' in 原始 else None
        if not isinstance(错误,dict):
            return ''
        详情段=[]
        for 字段名 in ('code','type','message'):
            字段值=错误[字段名] if 字段名 in 错误 else None
            if isinstance(字段值,str):
                详情段.append(字段值)
        return ' '.join(详情段)

    @staticmethod
    def 取头(响应头:object,头名:str)->object:
        '大小写不敏感取头'
        if 响应头 is None:
            return None
        if hasattr(响应头,'get'):
            字段值=响应头.get(头名)
            if 字段值 is not None:
                return 字段值
            for 字段名 in 响应头.keys() if hasattr(响应头,'keys') else []:
                if str(字段名).lower()==头名.lower():
                    return 响应头[字段名]
        return None

    @classmethod
    def 分类(类,原始:object,状态:int|None,响应头:object=None)->语言模型错误:
        '分类提供方错误，不信任任意响应字段'
        信封=原始 if isinstance(原始,dict) else {}
        错误=信封['error'] if isinstance(信封.get('error'),dict) else {}
        消息=错误['message'] if isinstance(错误.get('message'),str) else 'DeepSeek 消息请求失败（'+(str(状态) if 状态 is not None else '流错误')+'）'
        类型=错误['type'] if isinstance(错误.get('type'),str) else ''
        码字段=错误['code'] if isinstance(错误.get('code'),str) else ''
        详情=类型+' '+码字段+' '+消息
        #状态和类型一起决定错误码，配额与窗口用共享判定
        if 状态==401 or 状态==403 or 类型 in ('authentication_error','permission_error'):
            错误码='AUTH'
        elif 异常工具.是否配额耗尽(详情) or 状态==402:
            错误码=配额耗尽码
        elif 状态==429 or 类型=='rate_limit_error':
            错误码='RATE_LIMIT'
        elif 异常工具.是否上下文窗口溢出(详情):
            错误码='CONTEXT_WINDOW_EXCEEDED'
        elif 状态==400 or 状态==413 or 类型=='invalid_request_error':
            错误码='INVALID_REQUEST'
        elif (状态 is not None and 状态>=500) or 类型 in ('api_error','overloaded_error'):
            错误码='SERVER'
        else:
            错误码='SERVER' if 状态 is None else 'HTTP_'+str(状态)
        #Retry-After 可以是秒数，也可以是 HTTP 日期
        重试=类.取头(响应头,'retry-after')
        if 重试 is None:
            延迟=float('nan')
        elif 数字延迟.search(str(重试)) is not None:
            延迟=float(重试)*1000
        else:
            延迟=time.mktime(time.strptime(str(重试),'%a, %d %b %Y %H:%M:%S GMT'))*1000-time.time()*1000
        #请求号和正的重试延迟才放进失败选项
        请求号=类.取头(响应头,'request-id') or 类.取头(响应头,'x-request-id') or 类.取头(响应头,'x-deepseek-request-id')
        选项={}
        if 状态 is not None:
            选项['status']=状态
        if 请求号:
            选项['requestId']=标识构造工具.提供方请求标识(请求号)
        if math.isfinite(延迟) and 延迟>0:
            选项['providerRetryAfterMs']=延迟
        if 错误码==配额耗尽码:
            return 配额耗尽(消息,选项)
        return 语言模型错误(消息,错误码,选项)
