'创建表单和已存分享编辑共用的会话权限选项'
from __future__ import annotations
from collections.abc import Callable as 可调用
from .查看者能力 import 会话模式
__all__=['获取文案','会话模式选项']

def 获取文案(译函数:可调用|object,文案键:str,替换:dict|None=None)->str:
    '词典键保持英文。花括号占位在译完后替换'
    文本=译函数(文案键) if callable(译函数) else 文案键
    if not isinstance(文本,str):
        文本='' if 文本 is None else str(文本)
    if isinstance(替换,dict):
        for 占位名 in 替换:
            片段=替换[占位名]
            文本=文本.replace('{'+占位名+'}','' if 片段 is None else str(片段))
    return 文本

def 会话模式选项(译函数:可调用|object)->list:
    '两种会话权限，顺序跟宿主存的一样'
    选项=[]
    for 模式 in 会话模式:
        选项.append({'value':模式,'label':获取文案(译函数,'dialog.sessionMode.'+模式)})
    return 选项
