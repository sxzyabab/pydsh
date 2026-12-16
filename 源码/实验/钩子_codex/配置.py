'科德克斯事件表是本桥会跑的五个钩子点。跳过记录是解析时丢掉的非命令或异步钩子'
from ..钩子协议 import 诊断匹配器

科德克斯事件表=(
    'PreToolUse',
    'PostToolUse',
    'SessionStart',
    'UserPromptSubmit',
    'Stop',
)

def 当作对象(候选):
    '普通对象（非 None、非列表），否则 None'
    if isinstance(候选,dict):
        return 候选
    return None

def 解析科德克斯配置(原始):
    '把包装或裸的 Codex 事件图收成可跑配置。原始是 JSON dict'
    #根不是对象就空结果返回；有 hooks 包装用包装，否则把根当事件图。
    配置={}
    跳过记录=[]
    根=当作对象(原始)
    if 根 is None:
        return {'config':配置,'skipped':跳过记录}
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
                    跳过记录.append({'event':事件,'reason':'unsupported "'+类型+'" hook'})
                    continue
                if 'async' in 钩子 and 钩子['async'] is True:
                    跳过记录.append({'event':事件,'reason':'async hook'})
                    continue
                if 'command' not in 钩子 or not isinstance(钩子['command'],str):
                    continue
                条目={'command':钩子['command']}
                if 'timeout' in 钩子 and isinstance(钩子['timeout'],(int,float)) and not isinstance(钩子['timeout'],bool):
                    条目['timeoutSec']=float(钩子['timeout'])
                elif 'timeoutSec' in 钩子 and isinstance(钩子['timeoutSec'],(int,float)) and not isinstance(钩子['timeoutSec'],bool):
                    条目['timeoutSec']=float(钩子['timeoutSec'])
                命令列表.append(条目)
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
            匹配组={'hooks':命令列表}
            if 匹配器 is not None:
                匹配组['matcher']=匹配器
            组列表.append(匹配组)
        if len(组列表)>0:
            配置[事件]=组列表
    return {'config':配置,'skipped':跳过记录}
