'逻辑会话源观察者共用的不可变头检查'
from __future__ import annotations
lazy from ..异常 import 会话来源冲突

__all__=['会话头检查']


class 会话头检查:
    '同一逻辑会话源上的两份头必须逐字段相容'

    @staticmethod
    def 兼容(左头:dict,右头:dict):
        '拒绝同一逻辑会话源上互不兼容的观察'
        左深度=左头['delegationDepth'] if 'delegationDepth' in 左头 and 左头['delegationDepth'] is not None else 0
        右深度=右头['delegationDepth'] if 'delegationDepth' in 右头 and 右头['delegationDepth'] is not None else 0
        左种子=('isSeeded' in 左头) and 左头['isSeeded'] is True#只有显式 true 才算种子
        右种子=('isSeeded' in 右头) and 右头['isSeeded'] is True
        if (
            左头['version']!=右头['version']
            or 左头['id']!=右头['id']
            or 左头['createdAt']!=右头['createdAt']
            or (左头['cwd'] if 'cwd' in 左头 else None)!=(右头['cwd'] if 'cwd' in 右头 else None)
            or (左头['parentSession'] if 'parentSession' in 左头 else None)!=(右头['parentSession'] if 'parentSession' in 右头 else None)
            or 左种子!=右种子
            or 左深度!=右深度
        ):
            raise 会话来源冲突('会话「'+str(左头['id'])+'」的来源头冲突')
