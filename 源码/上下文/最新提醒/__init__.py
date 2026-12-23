'在每一步放进用户消息之后追加一行日期、星期、平台、语言的提醒，作为持久的用户消息写进会话。这一行是给模型看的固定措辞，字面量照上游，不译成中文'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 当前毫秒
from ...依赖.schemastery import 字符串字段
from ...模型后端.llm import 消息工具
from ..智能体命令 import 渲染#外层框复用该包的 系统提醒开 与 系统提醒闭，不另写字面量
from . import (
    异常,
    提醒,
    进程,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.作用域 import 作用域载体

__all__=['包名','最新提醒插件','配置']

包名='@deepseek-ai/dsh-latest-reminder'
来源种类='latest-reminder'#来源标签与 sections 名，回放与界面按它认这条消息
配置={#非法值使插件加载失败
    'language':字符串字段(),#星期与语言段的语言；省略取进程语言，进程语言不在八种里则为英文
    'timeZone':字符串字段(),#用户消息没报浏览器时区时，日期用的时区；省略取进程时区
}

@数据类(frozen=True)
class 最新提醒配置:
    '校验后的语言与回退时区。缺席表示加载时取进程值'
    语言:str|None
    时区名:str|None

def 报出的浏览器时区(消息:dict)->str|None:
    '这条用户消息自己报的浏览器时区；没报是 None。Web 宿主已把它规范成 IANA 名再写进 source'
    来源=消息['source'] if 'source' in 消息 else None
    if isinstance(来源,dict) and 'clientTimeZone' in 来源 and isinstance(来源['clientTimeZone'],str):
        return 来源['clientTimeZone']
    return None

def 组装提醒消息(文本:str)->dict:
    '把一行提醒装配成会话记录的用户角色消息。每段都是数字串或固定词，正文闭不上外层框'
    return 消息工具.创建用户消息({
        'content':[{'type':'text','text':渲染.系统提醒开+'\n'+文本+'\n'+渲染.系统提醒闭}],
        'source':{'kind':来源种类,'form':'snapshot','sections':[{'name':来源种类,'text':文本}]},
    })

class 最新提醒插件:
    '加载时定下语言与回退时区并校验时区，在 ctx 生命周期内登记一条前置的 pre-step 监听器'
    依赖=['agents']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '解析语言与回退时区并校验，登记监听器'
        上下文=自身.上下文
        配置值={} if 自身.配置值 is None else 自身.配置值
        原始语言=配置值['language'] if 'language' in 配置值 else None
        原始时区=配置值['timeZone'] if 'timeZone' in 配置值 else None
        配置=最新提醒配置(原始语言,原始时区)
        if 配置.语言 is not None:
            语言=提醒.解析语言(配置.语言)
        else:
            语言=进程.进程语言()
        时区名=进程.进程时区名() if 配置.时区名 is None else 配置.时区名
        回退时区=提醒.解析时区(时区名)#加载期解析一次，非法时区在这里失败，不退回任何默认

        def 监听预步骤(派发对象:作用域载体,载荷:dict,下一步:可调用)->dict:
            '先让后续监听器决定。进入时在本步最后一条本人消息后面追加一行提醒'
            决策=下一步()
            #本仓预步骤载荷不带中止信号，故只按拒绝与消息来源判定
            if 决策['kind']=='reject':
                return 决策
            进入消息=决策['messages'] if 'messages' in 决策 and 决策['messages'] is not None else []
            本人消息=None
            for 消息 in reversed(进入消息):
                来源=消息['source'] if 'source' in 消息 else None
                if isinstance(来源,dict) and 来源['kind']=='user':
                    本人消息=消息#本步最后一条本人消息，与上游 findLast 同义
                    break
            #工具结果步、以及本步没有本人消息的步都不追加
            if 本人消息 is None:
                return 决策
            报出时区=报出的浏览器时区(本人消息)
            时区=回退时区 if 报出时区 is None else 提醒.解析时区(报出时区)
            文本=提醒.渲染提醒(当前毫秒(),时区,语言)
            结果=dict(决策)
            结果['messages']=list(进入消息)+[组装提醒消息(文本)]
            return 结果

        上下文.监听('agent/pre-step',监听预步骤,{'前置':True})

default=最新提醒插件
