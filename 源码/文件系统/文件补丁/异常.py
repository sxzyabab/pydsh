from __future__ import annotations

class 补丁解析错误(ValueError):
    '补丁语法非法。消息含原始输入行号与原因'
    def __init__(自身,行号:int,原因:str):
        '行号从 1 计，含包装行。原因保持上游英文诊断'
        super().__init__(f'第 {行号} 行的补丁无效：{原因}')
