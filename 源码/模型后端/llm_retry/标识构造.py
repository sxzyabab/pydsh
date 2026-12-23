'一次请求步的重试链身份，同一条重试链共用。不校验，原样返回。'
from __future__ import annotations

__all__=('重试身份',)

def 重试身份(标识:str)->str:
    '把签发的重试链身份原样标成重试身份'
    return 标识#恒等，仅作标识构造
