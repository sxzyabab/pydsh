'标题栏、卡片和变更视图共用的状态推导'
from __future__ import annotations

__all__=['推导色调','色调文案','统计检查','生成检查摘要','选取旗标','判断需要处理','选取默认展开','查找当前变更请求','计算检查耗时']

汇总种类={'none':'none','pending':'running','success':'passed'}


def 色调文案(色调:str)->str:
    '卡片上的状态名'
    if 色调=='open':
        return '打开'
    if 色调=='blocked':
        return '需要处理'
    if 色调=='draft':
        return '草稿'
    if 色调=='merged':
        return '已合并'
    if 色调=='closed':
        return '已关闭'
    return '未知'


def 推导色调(快照:dict|None)->str:
    '打开的草稿始终是草稿。其余打开的，检查失败、被要求修改或冲突时是需要处理'
    if 快照 is None:
        return 'unknown'
    if 快照.get('state')!='open':
        return 快照.get('state')
    if 快照.get('draft'):
        return 'draft'
    if 快照.get('checksRollup')=='failure' or 快照.get('reviewDecision')=='changes-requested' or 快照.get('mergeability')=='conflicting':
        return 'blocked'
    return 'open'


def 统计检查(检查表:list)->dict:
    '按结果数检查'
    失败=0
    进行=0
    通过=0
    取消=0
    for 检查 in 检查表:
        检查状态=检查.get('state')
        if 检查状态=='failure':
            失败=失败+1
        elif 检查状态=='pending':
            进行=进行+1
        elif 检查状态=='success':
            通过=通过+1
        elif 检查状态=='cancelled':
            取消=取消+1
    其他=len(检查表)-失败-进行-通过-取消
    return {'failed':失败,'running':进行,'passed':通过,'cancelled':取消,'other':其他}


def 生成检查摘要(快照:dict)->dict:
    '用主机的汇总结果概括检查'
    if 快照.get('checksRollup')=='failure':
        if 快照.get('checksTruncated'):
            return {'kind':'failed','count':0}
        计数=统计检查(快照.get('checks') or [])
        if 计数['failed']==0 and 计数['cancelled']>0:
            return {'kind':'cancelled','count':计数['cancelled']}
        return {'kind':'failed','count':计数['failed']}
    return {'kind':汇总种类.get(快照.get('checksRollup'),'none')}


def 选取旗标(快照:dict)->str|None:
    '折叠卡片上最需要注意的一项。只有打开的变更请求有'
    if 快照.get('state')!='open':
        return None
    if 快照.get('reviewDecision')=='changes-requested':
        return 'changesRequested'
    if 快照.get('mergeability')=='conflicting':
        return 'conflicting'
    if 快照.get('draft'):
        return 'draft'
    return None


def 判断需要处理(条目:dict)->bool:
    '色调是需要处理时，标题栏带红点'
    return 推导色调(条目.get('snapshot'))=='blocked'


def 选取默认展开(条目表:list)->set:
    '恰好一个打开的变更请求时，它的卡片默认展开'
    打开=[条目['url'] for 条目 in 条目表 if isinstance(条目.get('snapshot'),dict) and 条目['snapshot'].get('state')=='open']
    if len(打开)==1:
        return set(打开)
    return set()


def 查找当前变更请求(状态:dict)->dict|None:
    '头分支就是当前检出分支的打开变更请求'
    检出=状态.get('checkout') or {}
    分支=None
    if 检出.get('state')=='ready':
        分支=检出.get('checkout',{}).get('branch')
    if 分支 is None:
        return None
    for 条目 in 状态.get('changeRequests') or []:
        快照=条目.get('snapshot')
        if isinstance(快照,dict) and 快照.get('state')=='open' and 快照.get('headBranch')==分支:
            return 条目
    return None


def 计算检查耗时(检查:dict)->float|None:
    '完成的检查跑了多久。时间不齐则 None'
    from datetime import datetime
    开始文本=检查.get('startedAt')
    结束文本=检查.get('completedAt')
    if 开始文本 is None or 结束文本 is None:
        return None
    try:
        开始时刻=datetime.fromisoformat(开始文本.replace('Z','+00:00'))
        结束时刻=datetime.fromisoformat(结束文本.replace('Z','+00:00'))
    except ValueError:
        return None
    毫秒=(结束时刻-开始时刻).total_seconds()*1000
    if 毫秒<0:
        return None
    return 毫秒
