'会话运行时用到的标识、格式版本和日志词表'
from __future__ import annotations

__all__=[
    '会话标识','会话词表工具',
    '会话格式版本','会话头字段','会话事件信封字段','消息角色按类型','表面事件类型',
]

会话格式版本=4

会话头字段=(
    'version',
    'id',
    'createdAt',
    'cwd',
    'parentSession',
    'isSeeded',
    'origin',
    'delegationDepth',
    'agentPreset',
)

会话事件信封字段=('type','seq','time','data','ignorable','sourceEventSeqs','surfaceOp')

#消息事件类型到消息角色的映射。表面可进类型、角色校验、模型输入都从这里派生
消息角色按类型=frozendict({
    'system/message':'system',
    'developer/message':'developer',
    'user/message':'user',
    'assistant/message':'assistant',
    'tool/result':'tool',
})

表面事件类型=frozenset(消息角色按类型)

class 会话词表工具:
    '日志词表上的纯操作：会话标识的铸造与记录形态的判定'

    @staticmethod
    def 会话标识(标识:str)->str:
        '会话 id。运行时就是原字符串'
        return 标识

    @staticmethod
    def 是否普通记录(记录:object)->bool:
        '原型字典才算。拒绝带行为的 dict 子类，它们不可能来自 JSON'
        return type(记录) is dict

会话标识=会话词表工具.会话标识
