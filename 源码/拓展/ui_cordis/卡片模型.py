from __future__ import annotations
import json
from dataclasses import dataclass as 数据类

__all__=['定义卡片','运行卡片','动作卡片']

@数据类(frozen=True)
class 定义卡:
    '一次定义调用摊开后的卡片。调用块上的线上字段不在这里'
    插件标识:object
    包标识:object
    名称:object
    用途:object
    宿主代码:object
    客户端代码:object
    输出:object
    错误摘要:object
    状态:str

@数据类(frozen=True)
class 运行卡:
    '一次运行调用摊开后的卡片。调用块上的线上字段不在这里'
    插件标识:object
    包标识:object
    运行标识:object
    模式:object
    序号:object
    输出:object
    错误摘要:object
    状态:str

@数据类(frozen=True)
class 动作卡:
    '一次停止或移除调用摊开后的卡片'
    插件标识:object
    输出:object
    错误摘要:object
    状态:str

def 首行(文本:str)->str:
    '折叠成一行，给错误摘要用'
    位置=文本.find('\n')
    if 位置==-1:
        return 文本
    return 文本[:位置]

def 串字段(源:dict,键:str)->str|None:
    '读非空字符串。空串和别的类型都当没有'
    值=源.get(键)
    if isinstance(值,str) and 值!='':
        return 值
    return None

def 解析参数(原文:str)->dict|None:
    '解析调用参数。截断的 JSON 当没有'
    try:
        解析=json.loads(原文)
    except ValueError:
        return None
    if isinstance(解析,dict):
        return 解析
    return None

def 结果文本(结果块:dict)->str|None:
    '把结果内容压成一段。没有正文时用错误名和码'
    段=[]
    for 内容项 in 结果块['content']:
        if isinstance(内容项,dict) and 内容项.get('type')=='text':
            段.append(内容项['text'])
        else:
            段.append(json.dumps(内容项,ensure_ascii=False,indent=2))
    文本='\n'.join(段)
    if 文本!='':
        return 文本
    错误=结果块.get('error')
    if 错误 is None:
        return None
    return str(错误['name'])+': '+str(错误['code'])

def 调用状态(调用块:dict)->str:
    'running、ok、error 或 stopped'
    if 'kind' not in 调用块:
        return 'running'
    错误=调用块.get('error')
    if isinstance(错误,dict) and 错误.get('code')=='interrupted':
        return 'stopped'
    if 调用块.get('isError'):
        return 'error'
    return 'ok'

def 元对象(调用块:dict)->dict|None:
    '成功落定且 meta 是对象时返回它'
    if 'kind' not in 调用块 or 调用块.get('isError'):
        return None
    元=调用块.get('meta')
    if isinstance(元,dict):
        return 元
    return None

def 参数原文(调用块:dict,已落定:bool)->str:
    '落定从 call 取，进行中从块上取。缺了是空串'
    if 已落定:
        调用=调用块.get('call')
        原文=调用.get('argsRaw') if isinstance(调用,dict) else None
    else:
        原文=调用块.get('argsRaw')
    if isinstance(原文,str):
        return 原文
    return ''

def 定义卡片(调用块:dict)->定义卡:
    '从定义调用的参数和结果做出一张卡片'
    已落定='kind' in 调用块
    原文=参数原文(调用块,已落定)
    参数=解析参数(原文)
    代码=None
    if 参数 is not None:
        代码值=参数.get('code')
        if isinstance(代码值,dict):
            代码=代码值
    状态=调用状态(调用块)
    输出=结果文本(调用块) if 已落定 else None
    元=元对象(调用块)
    #还没有 name 时用参数首行
    原始名=None if 原文=='' else 首行(原文)
    if 参数 is None:
        名称=原始名
    else:
        读名=串字段(参数,'name')
        名称=原始名 if 读名 is None else 读名
    return 定义卡(
        None if 元 is None else 串字段(元,'pluginId'),
        None if 元 is None else 串字段(元,'packageId'),
        名称,
        None if 参数 is None else 串字段(参数,'purpose'),
        None if 代码 is None else 串字段(代码,'host'),
        None if 代码 is None else 串字段(代码,'client'),
        输出,
        首行(输出) if 状态=='error' and 输出 is not None else None,
        状态,
    )

def 运行卡片(调用块:dict)->运行卡:
    '从运行调用的参数和结果做出一张卡片'
    已落定='kind' in 调用块
    原文=参数原文(调用块,已落定)
    参数=解析参数(原文)
    元=元对象(调用块)
    状态=调用状态(调用块)
    输出=结果文本(调用块) if 已落定 else None
    模式原文=None if 参数 is None else 串字段(参数,'mode')
    参数插件=None if 参数 is None else 串字段(参数,'pluginId')
    参数包=None if 参数 is None else 串字段(参数,'packageId')
    #元数据里的插件和包优先，空了才用参数
    if 元 is None:
        插件=参数插件
        包=参数包
    else:
        元插件=串字段(元,'pluginId')
        元包=串字段(元,'packageId')
        插件=参数插件 if 元插件 is None else 元插件
        包=参数包 if 元包 is None else 元包
    #只认 run 和 update
    if 模式原文=='run' or 模式原文=='update':
        模式=模式原文
    else:
        模式=None
    return 运行卡(
        插件,
        包,
        None if 元 is None else 串字段(元,'pluginRunId'),
        模式,
        调用块.get('seq') if 已落定 else None,
        输出,
        首行(输出) if 状态=='error' and 输出 is not None else None,
        状态,
    )

def 动作卡片(调用块:dict)->动作卡:
    '从停止或移除调用做出一张卡片'
    已落定='kind' in 调用块
    原文=参数原文(调用块,已落定)
    参数=解析参数(原文)
    状态=调用状态(调用块)
    输出=结果文本(调用块) if 已落定 else None
    插件=None
    if 参数 is not None:
        插件=串字段(参数,'pluginId')
        #有的调用把插件写在 id 上
        if 插件 is None:
            插件=串字段(参数,'id')
    return 动作卡(
        插件,
        输出,
        首行(输出) if 状态=='error' and 输出 is not None else None,
        状态,
    )
