from __future__ import annotations
from ..语音转写 import 校验波形

__all__=['语言表','语音输入错误','校验输入']

语言表=['auto','zh','en','yue','ja','ko']

from .异常 import 语音输入错误

def 校验输入(音频:object,语言:str,最大字节:int)->float:
    '校验录音后再碰原生识别器'
    if 语言 not in 语言表:
        raise 语音输入错误('不支持的 SenseVoice 语言')
    if len(音频)>最大字节:
        raise 语音输入错误('语音音频超过了工作进程的字节上限')
    try:
        return 校验波形(音频,最大字节/32000)
    except Exception as 错误:
        包装=语音输入错误('语音 WAV 无效')
        包装.__cause__=错误
        raise 包装
