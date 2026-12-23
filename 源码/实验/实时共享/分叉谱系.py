'共享会话的分支事实。只在投影通道上按读者发布，不写进会话日志'
from __future__ import annotations
__all__=['分叉谱系键','构造分叉谱系值']

分叉谱系键='forkLineage'

def 构造分叉谱系值(源会话标识:str)->dict:
    '读者能看见的分支都是他自己切的，工作区对他保持只读'
    return {
        'origin':'fork',
        'sourceSessionId':源会话标识,
        'authoredByViewer':True,
        'workspaceReadOnly':True,
    }
