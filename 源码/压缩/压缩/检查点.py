'''压缩检查点出处：每个后端用于替换用户消息的关联来源，以及识别已持久化检查点的判断。

出处是写进消息事件的线协议载荷，按白名单保留字典，驼峰键只在构造处出现。'''
from __future__ import annotations

检查点种类='compact-checkpoint'#消息出处的 kind 值，消费方靠它认出压缩检查点

class 检查点来源工具:
    '压缩检查点出处的构造与识别'
    @staticmethod
    def 构造出处(压缩事务标识:str,来源命令标识:str|None=None)->dict:
        '创建与一次压缩事务关联的检查点出处；没有来源命令时不写该键'
        出处={'kind':检查点种类,'compactionId':压缩事务标识}
        if 来源命令标识 is not None:
            出处['sourceCommandId']=来源命令标识
        return 出处

    @staticmethod
    def 是否检查点出处(出处:object)->bool:
        '测试已持久化的消息出处是否标识压缩检查点'
        if not isinstance(出处,dict):
            return False
        return ('kind' in 出处) and 出处['kind']==检查点种类
