'克劳德事件表是本桥会跑的钩子点。跳过记录是解析时丢掉的非命令钩子'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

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

class 配置对象工具:
    '钩子配置 JSON 里的普通对象判定'
    @staticmethod
    def 当作对象(候选:object)->dict|None:
        '普通对象（非 None、非列表），否则 None'
        if isinstance(候选,dict):
            return 候选
        return None

