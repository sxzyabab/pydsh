'非步骤事件行：请求、提示词、工具集、重试、审批和裁剪'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['位置回合步','事件指标','统计事件']


@数据类(frozen=True)
class 统计事件:
    '一行非步骤事件'
    回合: object
    步骤: object
    时刻: object
    种类: object
    原因: object
    新序列: bool
    提供方: object
    模型: object
    工具数: object
    表面操作: object
    字符: object
    新增: tuple
    移除: tuple
    遮蔽词数: object
    状态: object
    重试: object
    延迟毫秒: object
    错误: object
    标签: object

    @staticmethod
    def 从原始(值:dict)->统计事件:
        '事件指标字典收成对象'
        return 统计事件(
            值.get('turn'),值.get('step'),值.get('time'),值.get('kind'),
            值.get('reason'),值.get('series') is True,值.get('provider'),值.get('model'),
            值.get('toolCount'),值.get('surfaceOp'),值.get('chars'),
            tuple(值.get('added') or []),tuple(值.get('removed') or []),
            值.get('shadowedTokens'),值.get('status'),值.get('retry'),值.get('delayMs'),
            值.get('error'),值.get('label'),
        )


def 位置回合步(位置:object)->dict|None:
    '位置上解出的回合和步骤。窗口丢了位置就没有'
    if not isinstance(位置,dict):
        return None
    种类=位置.get('kind')
    if 种类=='turn':
        回合=位置.get('turn') or {}
        return {'turn':回合.get('turn'),'step':None}
    if 种类=='step':
        回合=位置.get('turn') or {}
        步=位置.get('step') or {}
        return {'turn':回合.get('turn'),'step':步.get('step')}
    return None


def 正文字数(内容:object)->int:
    '消息正文里文本块的字符数'
    字数=0
    for 块 in 内容 or []:
        if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str):
            字数=字数+len(块['text'])
    return 字数


def 工具变更(内容:object)->dict:
    '开发者消息里新增和移除的工具名'
    新增=[]
    移除=[]
    for 块 in 内容 or []:
        if not isinstance(块,dict) or not isinstance(块.get('toolName'),str):
            continue
        if 块.get('type')=='tool-addition':
            新增.append(块['toolName'])
        elif 块.get('type')=='tool-removal':
            移除.append(块['toolName'])
    return {'added':新增,'removed':移除}


def 空底(事件:dict,位置:object)->dict:
    '一行事件共用的空字段'
    定位=位置回合步(位置)
    return {
        'turn':None if 定位 is None else 定位.get('turn'),
        'step':None if 定位 is None else 定位.get('step'),
        'time':事件.get('time'),
        'reason':None,
        'series':False,
        'provider':None,
        'model':None,
        'toolCount':None,
        'surfaceOp':None,
        'chars':None,
        'added':[],
        'removed':[],
        'shadowedTokens':None,
        'status':None,
        'retry':None,
        'delayMs':None,
        'error':None,
        'label':None,
    }


def 事件指标(事件:object,位置:object)->统计事件|None:
    '把一条非步骤事件收成行。表不解释的事件返回空'
    if not isinstance(事件,dict):
        return None
    种类=事件.get('type')
    数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
    空指标=空底(事件,位置)
    #请求头记下提供方、模型和工具数
    if 种类=='request/header':
        请求头=数据.get('header') or {}
        配置=请求头.get('config') or {}
        工具=请求头.get('tools')
        指标行=dict(空指标)
        指标行['kind']='request-header'
        指标行['reason']=数据.get('reason')
        指标行['series']=数据.get('startsSeries') is True
        指标行['provider']=配置.get('provider')
        指标行['model']=配置.get('model')
        指标行['toolCount']=None if 工具 is None else len(工具)
        return 统计事件.从原始(指标行)
    #系统提示按追加、清空或替换记下字数
    if 种类=='system/message':
        消息=数据.get('message') or {}
        字数=正文字数(消息.get('content'))
        if 事件.get('surfaceOp')=='append':
            动作='append'
        elif 字数==0:
            动作='clear'
        else:
            动作='replace'
        指标行=dict(空指标)
        指标行['kind']='system-prompt'
        指标行['surfaceOp']=动作
        指标行['chars']=字数
        return 统计事件.从原始(指标行)
    #开发者消息只收工具注册表里的增减
    if 种类=='developer/message':
        消息=数据.get('message') or {}
        来源=消息.get('source') or {}
        if 来源.get('kind')!='tool-registry':
            return None
        变更=工具变更(消息.get('content'))
        if len(变更['added'])==0 and len(变更['removed'])==0:
            return None
        指标行=dict(空指标)
        指标行['kind']='tool-set'
        指标行['added']=变更['added']
        指标行['removed']=变更['removed']
        return 统计事件.从原始(指标行)
    #压缩裁剪只记被挡住的词数
    if 种类=='compaction/prune':
        指标行=dict(空指标)
        指标行['kind']='context-prune'
        指标行['shadowedTokens']=数据.get('shadowedTokenCount')
        return 统计事件.从原始(指标行)
    #这一次请求记下上下文窗口
    if 种类=='request/context':
        指标行=dict(空指标)
        指标行['kind']='request-context'
        指标行['provider']=数据.get('provider')
        指标行['model']=数据.get('model')
        指标行['status']=数据.get('systemPromptUpdate')
        指标行['chars']=数据.get('contextWindow')
        return 统计事件.从原始(指标行)
    #模型重试记下次数、延迟和失败句
    if 种类=='llm/retry':
        失败=数据.get('failure') or {}
        指标行=dict(空指标)
        指标行['kind']='model-retry'
        指标行['turn']=数据.get('turn')
        指标行['step']=数据.get('step')
        指标行['provider']=数据.get('provider')
        指标行['status']=数据.get('mode')
        指标行['retry']=数据.get('retry')
        指标行['delayMs']=数据.get('delayMs')
        指标行['error']=失败.get('message')
        return 统计事件.从原始(指标行)
    #一次模型尝试只记状态
    if 种类=='assistant/attempt':
        指标行=dict(空指标)
        指标行['kind']='model-attempt'
        指标行['turn']=数据.get('turn')
        指标行['step']=数据.get('step')
        指标行['status']='attempt'
        return 统计事件.从原始(指标行)
    #只收运行时或时间上下文的刷新
    if 种类=='user/message':
        来源=数据.get('source') or {}
        来源种类=来源.get('kind')
        if 来源种类 not in ('runtime-context','time-context'):
            return None
        指标行=dict(空指标)
        指标行['kind']='context-refresh'
        指标行['status']=来源种类
        指标行['chars']=正文字数(数据.get('content'))
        return 统计事件.从原始(指标行)
    #审批询问记下工具和原因
    if 种类=='approval/asked':
        指标行=dict(空指标)
        指标行['kind']='approval'
        指标行['status']='asked'
        指标行['label']=数据.get('toolName')
        指标行['error']=数据.get('reason')
        return 统计事件.从原始(指标行)
    #审批结果只记结局
    if 种类=='approval/decided':
        指标行=dict(空指标)
        指标行['kind']='approval'
        指标行['status']=数据.get('outcome')
        return 统计事件.从原始(指标行)
    return None
