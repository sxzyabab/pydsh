'结构化对象是干净退出时从 stdout 解出的普通对象。阻断退出码 2 表示钩子要求阻断'
from __future__ import annotations
import json
from .类型 import 钩子输出

阻断退出码=2

def 读取字符串(对象:dict,字段名:str)->str|None:
    '从 dict 读取字符串字段；缺席或类型不对则返回 None'
    if 字段名 not in 对象:
        return None
    字段值=对象[字段名]
    return 字段值 if isinstance(字段值,str) else None

def 读取布尔(对象:dict,字段名:str)->bool|None:
    '从 dict 读取布尔字段；缺席或类型不对则返回 None'
    if 字段名 not in 对象:
        return None
    字段值=对象[字段名]
    return 字段值 if isinstance(字段值,bool) else None

def 读取对象(候选:object)->dict|None:
    '普通对象（非 None、非列表），否则 None'
    if isinstance(候选,dict):
        return 候选
    return None

def 筛选顶层判定(候选:object)->str|None:
    '遗留顶层 decision 只允许 approve/block'
    return 候选 if 候选=='approve' or 候选=='block' else None

def 筛选专属判定(候选:object)->str|None:
    'permissionDecision 只允许 allow/deny/ask'
    return 候选 if 候选=='allow' or 候选=='deny' or 候选=='ask' else None

def 折入结构化(输出:dict,结构化对象:dict,期望事件名:str|None=None):
    '把结构化 stdout 对象折入输出（原地修改）。输出与结构化对象都是 dict'
    #公共字段在折入时写入输出，键缺席则保持原样。
    继续=读取布尔(结构化对象,'continue')
    if 继续 is not None:
        输出['continue']=继续
    停止原因=读取字符串(结构化对象,'stopReason')
    if 停止原因 is not None:
        输出['stopReason']=停止原因
    系统消息=读取字符串(结构化对象,'systemMessage')
    if 系统消息 is not None:
        输出['systemMessage']=系统消息
    顶层=筛选顶层判定(读取字符串(结构化对象,'decision'))
    if 顶层 is not None:
        输出['decision']=顶层
    顶层原因=读取字符串(结构化对象,'reason')
    if 顶层原因 is not None:
        输出['reason']=顶层原因

    #专属块缺席，或事件名与期望不一致时，后面的字段不再写入。
    if 'hookSpecificOutput' not in 结构化对象:
        return
    专属=读取对象(结构化对象['hookSpecificOutput'])
    if 专属 is None:
        return
    事件名=读取字符串(专属,'hookEventName')
    if 事件名 is not None:
        输出['hookEventName']=事件名
    if 期望事件名 is not None and 事件名!=期望事件名:
        return

    #事件名通过之后，权限、附加上下文和更新输入才覆盖到输出。
    权限=筛选专属判定(读取字符串(专属,'permissionDecision'))
    if 权限 is not None:
        输出['decision']=权限
    权限原因=读取字符串(专属,'permissionDecisionReason')
    if 权限原因 is not None:
        输出['reason']=权限原因
    附加=读取字符串(专属,'additionalContext')
    if 附加 is not None:
        输出['additionalContext']=附加
    if 'updatedInput' not in 专属:
        return
    更新输入=读取对象(专属['updatedInput'])
    if 更新输入 is not None:
        输出['updatedInput']=更新输入

def 解析钩子输出(退出码:int|None,标准输出:str|None,标准错误:str|None,期望事件名:str|None=None)->钩子输出:
    '将进程输出解码为方言无关的钩子结果。畸形 JSON 仍当作纯 stdout'
    修剪错误=(标准错误 if 标准错误 is not None else '').strip()
    修剪输出=(标准输出 if 标准输出 is not None else '').strip()
    输出={'exitCode':退出码,'stderr':修剪错误,'stdout':修剪输出}
    if 退出码==阻断退出码:
        输出['decision']='block'
        if len(修剪错误)>0:
            输出['reason']=修剪错误
    if 退出码==0:
        if 修剪输出.startswith('{'):
            结构化对象=None
            try:
                结构化对象=读取对象(json.loads(修剪输出))
            except json.JSONDecodeError:
                结构化对象=None
            if 结构化对象 is not None:
                折入结构化(输出,结构化对象,期望事件名)
    return 钩子输出.从原始(输出)
