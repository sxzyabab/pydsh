'抽象压缩服务：把一段表面跨度替换成摘要节点，并串行化同会话压缩'
from ...依赖.cordis import 服务
from .异常 import 压缩错误
from .工具配对 import 工具配对前平衡,工具配对后平衡
from .检查点 import (
    压缩检查点来源,
    是否压缩检查点来源,
)

__all__=[#仅中文公开名；Cordis 槽英文别名不入表
    '工具配对前平衡','工具配对后平衡',
    '压缩检查点来源','是否压缩检查点来源','压缩触发',
    '压缩错误','压缩引擎',
]

压缩触发=('pressure','context-overflow')#自动策略请后端考虑压缩的原因：压力或上下文溢出

class 压缩引擎(服务):
    '抽象压缩服务：替换一段表面跨度，并阻止同会话并发压缩'
    def __init__(自身,上下文):
        '以 compaction 名安装。直接实例化抽象类则失败'
        if type(自身) is 压缩引擎:
            raise 压缩错误('@deepseek-ai/dsh-compaction 是抽象压缩服务；请加载具体实现（如 compaction-basic）')
        super().__init__(上下文,'compaction')

    def 按需压缩(自身,智能体,触发):
        '按触发自动压缩。没有安全区间时返回 None，单块过大则无法靠压缩修复'
        raise NotImplementedError('CompactionEngine.compactIfNeeded')

    def 立即压缩(自身,智能体,来源命令标识=None):
        '显式压缩有用历史。空闲任务同步启动，预期失败抛手动压缩错误'
        raise NotImplementedError('CompactionEngine.compactNow')

    def 压缩区间(自身,起点,终点,智能体):
        '把闭区间表面节点收成摘要。两端须平衡，活动或反转的区间拒绝'
        raise NotImplementedError('CompactionEngine.compactRegion')

default=压缩引擎#框架槽
