'合并请求状态的 GraphQL 文档，以及把节点收成快照'
from __future__ import annotations
from ...代码托管 import 托管失败,托管不可用
from ..支撑.网址 import 头像网址,解析议题网址

__all__=[
    '人员页','轮询作业数','作业页大小','作业查询','状态查询',
    '需要合并检查','做成快照','做成检查','关闭议题列表',
]

人员页=20
轮询作业数=50
作业页大小=100
作业字段='name status allowFailure stage { name } webPath startedAt finishedAt'
合并请求片段=(
    'fragment MergeRequestStatus on MergeRequest {\n'
    '  iid title webUrl state draft updatedAt closedAt mergedAt\n'
    '  author { username }\n'
    '  sourceBranch targetBranch\n'
    '  diffRefs { baseSha headSha }\n'
    '  detailedMergeStatus mergeStatusEnum conflicts divergedFromTargetBranch rebaseInProgress\n'
    '  diffStatsSummary { additions deletions }\n'
    '  squash squashOnMerge squashReadOnly approved\n'
    '  resolvableDiscussionsCount resolvedDiscussionsCount\n'
    '  userPermissions { canMerge pushToSourceBranch updateMergeRequest }\n'
    '  approvedBy(first: '+str(人员页)+') { pageInfo { hasNextPage } nodes { username avatarUrl bot } }\n'
    '  reviewers(first: '+str(人员页)+') { pageInfo { hasNextPage } nodes { username avatarUrl bot mergeRequestInteraction { reviewState } } }\n'
    '  headPipeline { id status userPermissions { updatePipeline } jobs(first: $jobs, retried: false) { pageInfo { hasNextPage endCursor } nodes { '+作业字段+' } } }\n'
    '}'
)
作业查询=(
    'query($path: ID!, $iid: String!, $cursor: String!) {\n'
    '  project(fullPath: $path) { mergeRequest(iid: $iid) { diffRefs { headSha } headPipeline { jobs(first: '
    +str(作业页大小)+', after: $cursor, retried: false) {\n'
    '    pageInfo { hasNextPage endCursor } nodes { '+作业字段+' } } } } }\n'
    '}'
)
未决定=frozenset(('UNCHECKED','CHECKING','PREPARING','APPROVALS_SYNCING'))
未检查=frozenset(('UNCHECKED','CANNOT_BE_MERGED_RECHECK'))
等待中=frozenset(('UNREVIEWED','REVIEW_STARTED'))

def 状态查询(数量:int)->str:
    '一条查询读若干合并请求，别名 m<序号>'
    声明=['$jobs: Int!']+[f'$p{序号}: ID!, $i{序号}: String!' for 序号 in range(数量)]
    选=['m'+str(序号)+': project(fullPath: $p'+str(序号)+') { mergeRequestsFfOnlyEnabled mergeRequest(iid: $i'+str(序号)+') { ...MergeRequestStatus } }' for 序号 in range(数量)]
    return 'query('+ ', '.join(声明)+') {\n  '+'\n  '.join(选)+'\n}\n'+合并请求片段

def 需要合并检查(节点:dict)->bool:
    'GitLab 自变更后还没重算冲突时为真'
    枚举=节点.get('mergeStatusEnum')
    return 枚举 is not None and 枚举 in 未检查

def 合并方式(仅快进:bool,节点:dict)->list:
    '项目快进设置与压缩设置决定可用方式'
    基础='rebase' if 仅快进 else 'merge'
    if 节点.get('squashReadOnly'):
        return ['squash' if 节点.get('squashOnMerge') else 基础]
    if 节点.get('squash'):
        return ['squash',基础]
    return [基础,'squash']

def 评审结论(节点:dict,状态:str)->str:
    '请求改动优先，其次已批准，再是需要批准'
    for 评审人 in (节点.get('reviewers') or {}).get('nodes') or []:
        交互=评审人.get('mergeRequestInteraction') or {}
        if 交互.get('reviewState')=='REQUESTED_CHANGES':
            return 'changes-requested'
    if 节点.get('approved'):
        return 'approved'
    if 状态=='NOT_APPROVED':
        return 'review-required'
    return 'none'

def 结论词(状态:str)->str|None:
    '评审人状态收成结论'
    if 状态=='APPROVED':
        return 'approved'
    if 状态=='REQUESTED_CHANGES':
        return 'changes-requested'
    if 状态=='REVIEWED':
        return 'commented'
    if 状态=='UNAPPROVED':
        return 'dismissed'
    return None

def 评审人列表(节点:dict,宿主:str)->list:
    '先评审人后批准人，排除作者'
    作者=None
    if 节点.get('author') is not None:
        作者=节点['author']['username'].lower()
    结果=[]
    见过=set()
    def 加入(登录:str,条目:dict):
        键=登录.lower()
        if 键==作者 or 键 in 见过:
            return
        见过.add(键)
        结果.append(条目)
    for 评审人 in (节点.get('reviewers') or {}).get('nodes') or []:
        状态=((评审人.get('mergeRequestInteraction') or {}).get('reviewState')) or 'UNREVIEWED'
        加入(评审人['username'],{
            'kind':'bot' if 评审人.get('bot') else 'user',
            'login':评审人['username'],
            'avatarUrl':头像网址(宿主,评审人.get('avatarUrl')),
            'requested':状态 in 等待中,
            'codeOwner':False,
            'verdict':结论词(状态),
            'reviewedSha':None,
        })
    for 批准人 in (节点.get('approvedBy') or {}).get('nodes') or []:
        加入(批准人['username'],{
            'kind':'bot' if 批准人.get('bot') else 'user',
            'login':批准人['username'],
            'avatarUrl':头像网址(宿主,批准人.get('avatarUrl')),
            'requested':False,
            'codeOwner':False,
            'verdict':'approved',
            'reviewedSha':None,
        })
    return 结果

def 作业状态(作业:dict)->str:
    '作业状态收成检查状态'
    状态=作业.get('status')
    if 状态=='SUCCESS':
        return 'success'
    if 状态=='FAILED':
        return 'neutral' if 作业.get('allowFailure') else 'failure'
    if 状态 in ('CANCELED','CANCELING'):
        return 'cancelled'
    if 状态=='SKIPPED':
        return 'skipped'
    if 状态=='MANUAL':
        return 'skipped' if 作业.get('allowFailure') else 'pending'
    return 'pending'

def 做成检查(宿主:str,作业:dict,重跑:object)->dict:
    '一个作业收成检查项'
    路径=作业.get('webPath')
    阶段=作业.get('stage')
    return {
        'name':作业['name'],
        'state':作业状态(作业),
        'url':None if 路径 is None else 'https://'+宿主+路径,
        'workflow':None if 阶段 is None else 阶段.get('name'),
        'startedAt':作业.get('startedAt'),
        'completedAt':作业.get('finishedAt'),
        'rerun':重跑,
    }

def 检查总览(状态:str|None)->str:
    '流水线状态收成总览'
    if 状态 is None:
        return 'none'
    if 状态 in ('SUCCESS','SKIPPED'):
        return 'success'
    if 状态 in ('FAILED','CANCELED'):
        return 'failure'
    return 'pending'

def 做成快照(部件:dict)->dict|托管失败:
    '把合并请求节点收成快照；没有 diffRefs 则不可用'
    #没有 diff 就不可用；状态收成 open、closed 或 merged
    引用=部件['ref']
    节点=部件['node']
    差异引用=节点.get('diffRefs')
    if 差异引用 is None:
        return 托管不可用('合并请求 '+str(引用['number'])+' 还没有差异')
    原始状态=节点.get('state')
    if 原始状态=='merged':
        状态='merged'
    elif 原始状态=='closed':
        状态='closed'
    else:
        状态='open'
    #还在算是 unknown，有冲突是 conflicting，否则可合并
    合并状态=节点.get('detailedMergeStatus') or 'UNCHECKED'
    未定=合并状态 in 未决定 or 需要合并检查(节点) or 节点.get('mergeStatusEnum')=='CHECKING'
    if 未定:
        可合并='unknown'
    elif 节点.get('conflicts') or 合并状态=='CONFLICT':
        可合并='conflicting'
    else:
        可合并='mergeable'
    #拼快照：合并方式、评审、检查和会关闭的议题
    宿主=引用['repository']['host']
    打开=状态=='open'
    流水线=节点.get('headPipeline')
    重跑=None if 流水线 is None else 流水线.get('id')
    权限=节点.get('userPermissions') or {}
    可变基=打开 and 节点.get('divergedFromTargetBranch') and not 节点.get('rebaseInProgress') and 可合并!='conflicting' and 权限.get('pushToSourceBranch')
    统计=节点.get('diffStatsSummary') or {}
    评审人页=(节点.get('reviewers') or {}).get('pageInfo') or {}
    批准页=((节点.get('approvedBy') or {}).get('pageInfo') or {})
    关闭时刻=None
    if 状态=='merged':
        关闭时刻=节点.get('mergedAt') or 节点.get('closedAt')
    elif 状态=='closed':
        关闭时刻=节点.get('closedAt')
    结果={
        'ref':引用,
        'url':节点['webUrl'],
        'title':节点['title'],
        'state':状态,
        'draft':节点.get('draft',False),
        'author':None if 节点.get('author') is None else 节点['author']['username'],
        'headBranch':节点['sourceBranch'],
        'headSha':差异引用['headSha'],
        'baseBranch':节点['targetBranch'],
        'additions':统计.get('additions') or 0,
        'deletions':统计.get('deletions') or 0,
        'mergeability':可合并,
        'mergeReady':打开 and not 节点.get('draft') and 合并状态=='MERGEABLE' and 可合并=='mergeable' and 权限.get('canMerge'),
        'mergeMethods':合并方式(部件['fastForwardOnly'],节点),
        'branchUpdates':['rebase'] if 可变基 else [],
        'reviewDecision':评审结论(节点,合并状态),
        'reviewers':评审人列表(节点,宿主),
        'reviewersTruncated':bool(评审人页.get('hasNextPage')) or bool(批准页.get('hasNextPage')),
        'canRequestReviews':打开 and 权限.get('updateMergeRequest'),
        'checks':[做成检查(宿主,作业,重跑) for 作业 in 部件['jobs']],
        'checksRollup':检查总览(None if 流水线 is None else 流水线.get('status')),
        'checksTruncated':部件['jobsTruncated'],
        'canRerunChecks':打开 and bool((流水线 or {}).get('userPermissions',{}).get('updatePipeline')),
        'unresolvedThreads':max(0,(节点.get('resolvableDiscussionsCount') or 0)-(节点.get('resolvedDiscussionsCount') or 0)),
        'threadsTruncated':False,
        'closingIssues':部件['closingIssues'],
        'closingIssuesTruncated':部件['closingIssuesTruncated'],
        'updatedAt':节点['updatedAt'],
        'closedAt':关闭时刻,
    }
    if 差异引用.get('baseSha') is not None:
        结果['baseSha']=差异引用['baseSha']
    return 结果

def 关闭议题列表(体:object,上限:int)->dict|None:
    'REST closes_issues；结构不对返回 None'
    if not isinstance(体,list):
        return None
    议题=[]
    for 项 in 体:
        if not isinstance(项,dict):
            return None
        if not isinstance(项.get('iid'),int) or not isinstance(项.get('title'),str) or not isinstance(项.get('web_url'),str):
            return None
        位置=解析议题网址(项['web_url'])
        if 位置 is None:
            continue
        议题.append({
            'repository':{'forge':'gitlab','host':位置['host'],'owner':位置['owner'],'name':位置['name']},
            'number':项['iid'],
            'title':项['title'],
            'state':'closed' if 项.get('state')=='closed' else 'open',
            'url':项['web_url'],
        })
    return {'issues':议题[:上限],'truncated':len(议题)>上限}
