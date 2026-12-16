'本应用转发宿主事件白名单的唯一出处。提要是新增会话摘要'

def 交还会话标识(会话标识):
    '载荷就是会话标识'
    return 会话标识

def 获取提要会话标识(提要):
    '从新增会话提要获取会话标识'
    return 提要['sessionId']

#宿主事件转发白名单。event 是线名，mode 为 emit 或 waterfall
远程转发事件=(
    {'event':'agent-preset/selected','mode':'emit'},
    {'event':'approval/request','mode':'waterfall'},
    {'event':'api-session/activity','mode':'emit','resources':{'session':交还会话标识}},
    {'event':'api-session/added','mode':'emit','resources':{'session':获取提要会话标识}},
    {'event':'api-session/error','mode':'emit','resources':{'session':交还会话标识}},
    {'event':'api-session/removed','mode':'emit','resources':{'session':交还会话标识}},
    {'event':'api-session/status','mode':'emit','resources':{'session':交还会话标识}},
    {'event':'commands/change','mode':'emit'},
    {'event':'deepseek-account/session-expired','mode':'emit'},
    {'event':'deepseek-account/model-sign-in-required','mode':'emit'},
    {'event':'credentials/record-updated','mode':'emit'},
    {'event':'credentials/reference-updated','mode':'emit'},
    {'event':'goal/activation-changed','mode':'emit'},
    {'event':'cordis/request-run','mode':'emit'},
    {'event':'cordis/request-run-resolved','mode':'emit'},
    {'event':'cordis/dynamic-package','mode':'emit'},
    {'event':'cordis/dynamic-retract','mode':'emit'},
    {'event':'cordis/inspect-query','mode':'emit'},
    {'event':'cordis/inspect-query-resolved','mode':'emit'},
    {'event':'llm/adapters-updated','mode':'emit'},
    {'event':'permission-presets/catalog-changed','mode':'emit'},
    {'event':'plugin-manager/changed','mode':'emit'},
    {'event':'plugin-manager/install-log','mode':'emit'},
    {'event':'plugin-manager/install-state','mode':'emit'},
    {'event':'plugin-market/changed','mode':'emit'},
    {'event':'settings/document-updated','mode':'emit'},
    {'event':'schedule/changed','mode':'emit'},
    {'event':'user-questions/request','mode':'waterfall'},
)

__all__=['远程转发事件','交还会话标识','获取提要会话标识']
