'抽象压缩服务：把一段表面跨度替换成摘要节点，并串行化同会话压缩'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .异常 import 压缩错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

压缩触发=('pressure','context-overflow')#自动策略请后端考虑压缩的原因：压力或上下文溢出

class 压缩引擎(服务):
    '抽象压缩服务：替换一段表面跨度，并阻止同会话并发压缩'
    def __init__(自身,上下文:上下文):
        '以 compaction 名安装。直接实例化抽象类则失败'
        if type(自身) is 压缩引擎:
            raise 压缩错误('压缩服务是抽象的，请加载具体实现（如 基础压缩）')
        super().__init__(上下文,'compaction')

    def 按需压缩(自身,智能体:object,触发:str)->object|None:
        '按触发自动压缩。没有安全区间时返回 None，单块过大则无法靠压缩修复'
        raise NotImplementedError('压缩引擎没有实现按需压缩')

    def 立即压缩(自身,智能体:object,来源命令标识:str|None=None)->object|None:
        '显式压缩有用历史。空闲任务同步启动，预期失败抛手动压缩错误'
        raise NotImplementedError('压缩引擎没有实现立即压缩')

    def 压缩区间(自身,起点:int,终点:int,智能体:object)->object:
        '把闭区间表面节点收成摘要。两端须平衡，活动或反转的区间拒绝'
        raise NotImplementedError('压缩引擎没有实现压缩区间')

default=压缩引擎#框架槽
