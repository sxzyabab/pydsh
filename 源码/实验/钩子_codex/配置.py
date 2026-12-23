'科德克斯事件表是本桥会跑的五个钩子点。跳过记录是解析时丢掉的非命令或异步钩子'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ..钩子协议 import 诊断匹配器,命令钩子,匹配组

科德克斯事件表=(
    'PreToolUse',
    'PostToolUse',
    'SessionStart',
    'UserPromptSubmit',
    'Stop',
)

@数据类(frozen=True)
class 跳过钩子:
    '解析时丢掉的非命令或异步钩子'
    事件:str
    原因:str

@数据类(frozen=True)
class 科德克斯解析结果:
    '可跑配置与跳过记录。配置按事件名索引匹配组'
    配置:dict
    跳过:tuple

def 当作对象(候选:object)->dict|None:
    '普通对象（非 None、非列表），否则 None'
    if isinstance(候选,dict):
        return 候选
    return None

def 解析科德克斯配置(原始:object)->科德克斯解析结果:
    '把包装或裸的 Codex 事件图收成可跑配置。原始是 JSON dict'
    #根不是对象就空结果返回；有 hooks 包装用包装，否则把根当事件图。
    配置={}
    跳过记录=[]
    根=当作对象(原始)
    if 根 is None:
        return 科德克斯解析结果(配置,tuple(跳过记录))
    if 'hooks' in 根:
        钩子图=当作对象(根['hooks'])
    else:
        钩子图=None
    if 钩子图 is None:
        钩子图=根

    #只收五个已知事件，缺席或组列表不成型就跳过该事件。
    for 事件 in 科德克斯事件表:
        if 事件 not in 钩子图:
            continue
        原始组列表=钩子图[事件]
        if not isinstance(原始组列表,list):
            continue
        组列表=[]
        for 原始组 in 原始组列表:
            组=当作对象(原始组)
            if 组 is None or 'hooks' not in 组 or not isinstance(组['hooks'],list):
                continue
            命令列表=[]

            #非命令和异步记入跳过；同步命令留下原文，这里不做替换。
            for 原始钩子 in 组['hooks']:
                钩子=当作对象(原始钩子)
                if 钩子 is None:
                    continue
                if 'type' in 钩子 and isinstance(钩子['type'],str):
                    类型=钩子['type']
                else:
                    类型='command'
                if 类型!='command':
                    跳过记录.append(跳过钩子(事件,'unsupported "'+类型+'" hook'))
                    continue
                if 'async' in 钩子 and 钩子['async'] is True:
                    跳过记录.append(跳过钩子(事件,'async hook'))
                    continue
                if 'command' not in 钩子 or not isinstance(钩子['command'],str):
                    continue
                超时秒=None
                if 'timeout' in 钩子 and isinstance(钩子['timeout'],(int,float)) and not isinstance(钩子['timeout'],bool):
                    超时秒=float(钩子['timeout'])
                elif 'timeoutSec' in 钩子 and isinstance(钩子['timeoutSec'],(int,float)) and not isinstance(钩子['timeoutSec'],bool):
                    超时秒=float(钩子['timeoutSec'])
                命令列表.append(命令钩子(钩子['command'],超时秒))
            if len(命令列表)==0:
                continue

            #没有匹配主体的事件丢掉 matcher；非法正则会拒绝整份配置。
            if 事件=='UserPromptSubmit' or 事件=='Stop':
                匹配器=None
            elif 'matcher' in 组 and isinstance(组['matcher'],str):
                匹配器=组['matcher']
            else:
                匹配器=None
            诊断=诊断匹配器(匹配器,'codex')
            if 诊断 is not None:
                raise SyntaxError(诊断+' 于事件 '+repr(事件))
            组列表.append(匹配组(tuple(命令列表),匹配器))
        if len(组列表)>0:
            配置[事件]=tuple(组列表)
    return 科德克斯解析结果(配置,tuple(跳过记录))
