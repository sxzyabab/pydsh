'逻辑会话源观察者共用的不可变头检查'
from ..异常 import 会话来源冲突

__all__=['校验会话头兼容']

def 校验会话头兼容(左头,右头):
    '拒绝同一逻辑会话源上互不兼容的观察'
    左深度=左头['delegationDepth'] if 'delegationDepth' in 左头 and 左头['delegationDepth'] is not None else 0
    右深度=右头['delegationDepth'] if 'delegationDepth' in 右头 and 右头['delegationDepth'] is not None else 0
    if (
        左头['version']!=右头['version']
        or 左头['id']!=右头['id']
        or 左头['createdAt']!=右头['createdAt']
        or (左头['cwd'] if 'cwd' in 左头 else None)!=(右头['cwd'] if 'cwd' in 右头 else None)
        or (左头['parentSession'] if 'parentSession' in 左头 else None)!=(右头['parentSession'] if 'parentSession' in 右头 else None)
        or (左头.get('isSeeded') is True)!=(右头.get('isSeeded') is True)
        or 左深度!=右深度
    ):
        raise 会话来源冲突('会话「'+str(左头['id'])+'」的来源头冲突')
