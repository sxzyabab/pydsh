'''语音控制器对外的目录、上限与转写请求。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['录音上限','语音目录','控制器转写请求','选择补丁']


@数据类(frozen=True)
class 录音上限:
    '录音接收上限'
    最大音频字节:int
    最大时长秒:int


@数据类(frozen=True)
class 语音目录:
    '提供方快照加上录音上限'
    提供方:tuple
    选择:object
    最大音频字节:int
    最大时长秒:int


@数据类(frozen=True)
class 控制器转写请求:
    '界面交来的规范 WAV'
    音频基64:str
    提供方标识:str|None=None
    语言:str|None=None

    @classmethod
    def 从原始(类,数据:dict)->控制器转写请求:
        '从线路字典读出请求'
        提供方标识=数据['providerId'] if 'providerId' in 数据 else None
        语言=数据['language'] if 'language' in 数据 else None
        return 类(数据['audioBase64'],提供方标识,语言)


@数据类(frozen=True)
class 选择补丁:
    '用户改过的偏好'
    提供方标识:str|None=None
    语言:str|None=None

    @classmethod
    def 从原始(类,数据:dict)->选择补丁:
        '从线路字典读出补丁'
        提供方标识=数据['providerId'] if 'providerId' in 数据 else None
        语言=数据['language'] if 'language' in 数据 else None
        return 类(提供方标识,语言)
