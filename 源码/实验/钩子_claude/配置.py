'克劳德事件表是本桥会跑的钩子点。跳过记录是解析时丢掉的非命令钩子'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ..钩子协议 import 诊断匹配器,命令钩子,匹配组

克劳德事件表=(
    'SessionStart',
    'UserPromptSubmit',
    'PreToolUse',
    'PostToolUse',
    'Stop',
    'SubagentStart',
    'SubagentStop',
)

@数据类(frozen=True)
class 跳过钩子:
    '解析时丢掉的非命令钩子'
    事件:str
    类型:str

@数据类(frozen=True)
class 克劳德解析结果:
    '可跑配置与跳过记录。配置按事件名索引匹配组'
    配置:dict
    跳过:tuple

def 当作对象(候选:object)->dict|None:
    '普通对象（非 None、非列表），否则 None'
    if isinstance(候选,dict):
        return 候选
    return None

def 替换命令(命令:str,变量:dict|None=None)->str:
    '对命令字符串做 `${CLAUDE_PLUGIN_ROOT}` / `${CLAUDE_PROJECT_DIR}` 替换。变量未设置的记号保持原文。变量是 dict'
    if 变量 is None:
        变量={}
    输出=命令
    if 'pluginRoot' in 变量 and 变量['pluginRoot'] is not None:
        输出=输出.replace('${CLAUDE_PLUGIN_ROOT}',变量['pluginRoot'])
    if 'projectDir' in 变量 and 变量['projectDir'] is not None:
        输出=输出.replace('${CLAUDE_PROJECT_DIR}',变量['projectDir'])
    return 输出

def 解析克劳德代码配置(原始:object,变量:dict|None=None)->克劳德解析结果:
    '把设置或裸的事件图收成可跑配置。原始是 JSON dict'
    #没传入变量就按空表替换；有 hooks 包装用包装，否则把根当事件图。
    if 变量 is None:
        变量={}
    配置={}
    跳过记录=[]
    根=当作对象(原始)
    if 根 is None:
        return 克劳德解析结果(配置,tuple(跳过记录))
    if 'hooks' in 根:
        钩子图=当作对象(根['hooks'])
    else:
        钩子图=None
    if 钩子图 is None:
        钩子图=根

    #只收已知事件，缺席或组列表不成型就跳过该事件。
    for 事件 in 克劳德事件表:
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

            #非命令记入跳过；留下的命令在此刻替换占位符。
            for 原始钩子 in 组['hooks']:
                钩子=当作对象(原始钩子)
                if 钩子 is None:
                    continue
                if 'type' in 钩子 and isinstance(钩子['type'],str):
                    类型=钩子['type']
                else:
                    类型='command'
                if 类型!='command':
                    跳过记录.append(跳过钩子(事件,类型))
                    continue
                if 'command' not in 钩子 or not isinstance(钩子['command'],str):
                    continue
                超时秒=None
                if 'timeout' in 钩子 and isinstance(钩子['timeout'],(int,float)) and not isinstance(钩子['timeout'],bool):
                    超时秒=float(钩子['timeout'])
                命令列表.append(命令钩子(替换命令(钩子['command'],变量),超时秒))
            if len(命令列表)==0:
                continue

            #没有匹配主体的事件丢掉 matcher；非法正则会拒绝整份配置。
            if 事件=='UserPromptSubmit' or 事件=='Stop':
                匹配器=None
            elif 'matcher' in 组 and isinstance(组['matcher'],str):
                匹配器=组['matcher']
            else:
                匹配器=None
            诊断=诊断匹配器(匹配器,'claude-code')
            if 诊断 is not None:
                raise SyntaxError(诊断+' 于事件 '+repr(事件))
            组列表.append(匹配组(tuple(命令列表),匹配器))
        if len(组列表)>0:
            配置[事件]=tuple(组列表)
    return 克劳德解析结果(配置,tuple(跳过记录))
