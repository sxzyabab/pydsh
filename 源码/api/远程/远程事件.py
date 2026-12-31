'本应用转发宿主事件白名单的唯一出处。提要是新增会话摘要'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['转发事件资源','转发事件条目','远程转发事件']

@数据类(frozen=True)
class 转发事件资源:
    '一条转发事件交给访问控制时声明的资源种类与标识读取器'
    种类:str
    读取标识:object

@数据类(frozen=True)
class 转发事件条目:
    '白名单上的一条宿主事件及其转发模式与资源声明'
    事件名:str
    模式:str
    资源表:tuple=()

    @staticmethod
    def 交还会话标识(会话标识:str)->str:
        '载荷就是会话标识'
        return 会话标识

    @staticmethod
    def 获取提要会话标识(提要:dict)->str:
        '从新增会话提要获取会话标识'
        return 提要['sessionId']

#宿主事件转发白名单。event 是线名，模式为 emit 或 waterfall
远程转发事件=(
    转发事件条目('agent-preset/selected','emit'),
    转发事件条目('approval/request','waterfall'),
    转发事件条目('api-session/activity','emit',(
        转发事件资源('session',转发事件条目.交还会话标识),
    )),
    转发事件条目('api-session/added','emit',(
        转发事件资源('session',转发事件条目.获取提要会话标识),
    )),
    转发事件条目('api-session/error','emit',(
        转发事件资源('session',转发事件条目.交还会话标识),
    )),
    转发事件条目('api-session/removed','emit',(
        转发事件资源('session',转发事件条目.交还会话标识),
    )),
    转发事件条目('api-session/status','emit',(
        转发事件资源('session',转发事件条目.交还会话标识),
    )),
    转发事件条目('commands/change','emit'),
    转发事件条目('deepseek-account/session-expired','emit'),
    转发事件条目('deepseek-account/model-sign-in-required','emit'),
    转发事件条目('credentials/record-updated','emit'),
    转发事件条目('credentials/reference-updated','emit'),
    转发事件条目('goal/activation-changed','emit'),
    转发事件条目('cordis/request-run','emit'),
    转发事件条目('cordis/request-run-resolved','emit'),
    转发事件条目('cordis/dynamic-package','emit'),
    转发事件条目('cordis/dynamic-retract','emit'),
    转发事件条目('cordis/inspect-query','emit'),
    转发事件条目('cordis/inspect-query-resolved','emit'),
    转发事件条目('llm/adapters-updated','emit'),
    转发事件条目('permission-presets/catalog-changed','emit'),
    转发事件条目('plugin-manager/changed','emit'),
    转发事件条目('plugin-manager/install-log','emit'),
    转发事件条目('plugin-manager/install-state','emit'),
    转发事件条目('plugin-market/changed','emit'),
    转发事件条目('settings/document-updated','emit'),
    转发事件条目('schedule/changed','emit'),
    转发事件条目('user-questions/request','waterfall'),
)
