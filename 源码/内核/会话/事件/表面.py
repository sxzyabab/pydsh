from ....基础设施.通用工具 import 是否非负安全整数
from ..异常 import 表面错误
from .类型 import 表面事件类型,是否普通记录

__all__=[
    '是否可进表面类型','是否表面事件','是否追加表面事件','是否替换表面事件',
    '事件派生消息','校验会话事件数据',
]

def 是否可进表面类型(类型):
    '某事件类型能否加入模型可见表面（对齐类型.表面事件类型）'
    return 类型 in 表面事件类型
def 是否表面事件(事件):
    '把事件收窄为带必需标记的可进表面事件'
    if ('type' not in 事件) or 事件['type'] not in 表面事件类型:
        return False
    return 'surfaceOp' in 事件
def 是否追加表面事件(事件):
    '把事件收窄为追加源表面事件'
    return 是否表面事件(事件) and 事件['surfaceOp']=='append'
def 是否替换表面事件(事件):
    '把事件收窄为表面替换'
    return 是否表面事件(事件) and 事件['surfaceOp']!='append'
def 事件派生消息(事件,投影消息=None):
    '把单条事件投影成它派生出的 LLM 消息；不产出消息则为 None。调用方重建模型输入时传入同一前缀 foldSurface 的 projectedMessages；无该表则读原始事件内容'
    if 投影消息 is not None:
        序号=事件.get('seq')
        if 序号 in 投影消息:
            return 投影消息[序号]
    类型=事件.get('type')
    if 类型=='user/message':
        return 事件['data']
    if 类型=='system/message' or 类型=='developer/message' or 类型=='assistant/message':
        消息=事件['data']['message']
        if len(消息['content'])==0:
            return None
        return 消息
    if 类型=='tool/result':
        return 事件['data']['message']
    return None
def 校验会话事件数据(事件,主题):
    '拒绝非规范请求头字段、开发者角色与内容、以及自相矛盾的工具失败元数据'
    数据=事件.get('data')
    类型=事件.get('type')
    # 表面上的消息：developer 角色要和 tool-change 成对，追加工具时才要 headerSeq
    if 是否可进表面类型(类型) and 是否普通记录(数据):
        消息=数据 if 类型=='user/message' else 数据.get('message')
        if 是否普通记录(消息):
            if (类型=='developer/message')!=(消息.get('role')=='developer'):
                raise 表面错误(主题+' developer/message 与 developer 角色必须同时出现')
            内容=消息.get('content')
            if 消息.get('role')!='developer' and isinstance(内容,list):
                for 块 in 内容:
                    if 是否普通记录(块) and 块.get('type') in ('tool-addition','tool-removal'):
                        raise 表面错误(主题+' tool-change 块要求 developer 角色')
            if 类型=='developer/message' and isinstance(内容,list):
                有追加=False
                for 块 in 内容:
                    if not 是否普通记录(块):
                        continue
                    块类型=块.get('type')
                    if 块类型 not in ('tool-addition','tool-removal'):
                        continue
                    工具名=块.get('toolName')
                    if not isinstance(工具名,str) or len(工具名)==0:
                        raise 表面错误(f'{主题} {块类型} 需要非空 toolName')
                    if 块类型=='tool-addition':
                        有追加=True
                        if 'tool' in 块:
                            raise 表面错误(主题+' tool-addition 必须省略内联 tool 定义')
                if (not 是否非负安全整数(数据.get('headerSeq'))) if 有追加 else ('headerSeq' in 数据):
                    raise 表面错误(主题+' 恰好在存在工具追加时需要 headerSeq')
    # 请求头不许带 system，也不许留空的 tools 或 adapterDefaults
    if 类型=='request/header':
        if not 是否普通记录(数据):
            raise 表面错误(主题+' 的 data 必须是对象')
        头=数据.get('header')
        if not 是否普通记录(头):
            raise 表面错误(主题+' 的 header 必须是对象')
        if 'system' in 头:
            raise 表面错误(主题+' 必须省略 header.system；改用 system/message')
        工具=头.get('tools')
        if isinstance(工具,list) and len(工具)==0:
            raise 表面错误(主题+' 必须省略空的 tools')
        默认=头.get('adapterDefaults')
        if 是否普通记录(默认) and len(默认)==0:
            raise 表面错误(主题+' 必须省略空的 adapterDefaults')
    # 工具结果一旦带 error，消息必须标成失败
    elif 类型=='tool/result':
        if not 是否普通记录(数据):
            raise 表面错误(主题+' 的 data 必须是对象')
        if 'error' not in 数据:
            return
        消息=数据.get('message')
        if (not 是否普通记录(消息)) or 消息.get('isError') is not True:
            raise 表面错误(主题+' 的 error 要求 message.isError === true')
