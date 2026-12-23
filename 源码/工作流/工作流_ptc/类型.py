'宿主交给宾客之前的上限'
from __future__ import annotations
from dataclasses import dataclass as 数据类
__all__=['工作者上限','上限到宾客']

@数据类(frozen=True)
class 工作者上限:
    '一次运行里宾客钩子要遵守的数字'
    最大并发:int
    总数上限:int
    每次最大条目:int
    同步超时毫秒:int

def 上限到宾客(上限:工作者上限)->dict:
    '宾客脚本只认识这些英文键'
    return {
        'maxConcurrentAgents':上限.最大并发,
        'maxTotalAgents':上限.总数上限,
        'maxItemsPerCall':上限.每次最大条目,
        'syncTimeoutMs':上限.同步超时毫秒,
    }
