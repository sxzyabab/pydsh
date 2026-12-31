'浏览器面控制载荷：提示请求与回执。进程内只传这些对象，线协议字典只在从原始与转字典出现'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '子智能体地址','子智能体提示请求','子智能体提示回执','子智能体打断回执',
]


@数据类(frozen=True)
class 子智能体地址:
    '耐久父/子浏览地址'
    父会话标识:str
    子会话标识:str
    模式:str

    def 转字典(自身)->dict:
        '写成线协议地址'
        return {
            'parentSessionId':自身.父会话标识,
            'childSessionId':自身.子会话标识,
            'mode':自身.模式,
        }

    @classmethod
    def 从原始(类,数据:dict)->子智能体地址:
        '从线协议地址读出'
        return 类(数据['parentSessionId'],数据['childSessionId'],数据['mode'])


@数据类(frozen=True)
class 子智能体提示请求:
    '发给可续运行直接子体的一条人类消息'
    请求标识:str
    父会话标识:str
    子会话标识:str
    模式:str
    投递:str
    内容:tuple
    客户端时区:str|None=None

    @classmethod
    def 从原始(类,数据:dict)->子智能体提示请求:
        '从线协议提示载荷读出。校验通过后才调用'
        return 类(
            数据['requestId'],
            数据['parentSessionId'],
            数据['childSessionId'],
            数据['mode'],
            数据['delivery'],
            tuple(数据['content']),
            数据['clientTimeZone'] if 'clientTimeZone' in 数据 else None,
        )


@数据类(frozen=True)
class 子智能体提示回执:
    '收件箱接受后的消息身份'
    消息标识:str

    def 转字典(自身)->dict:
        '写成线协议回执'
        return {'messageId':自身.消息标识}


@数据类(frozen=True)
class 子智能体打断回执:
    '打断请求已准入的统一回执'
    已接受:bool=True

    def 转字典(自身)->dict:
        '写成线协议回执'
        return {'accepted':True}
