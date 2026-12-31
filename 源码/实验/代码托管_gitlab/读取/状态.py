'合并请求状态的 GraphQL 文档，以及把节点收成快照'
from __future__ import annotations

__all__=[
    '人员页','轮询作业数','作业页大小','作业查询','合并请求片段','状态工具',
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
未检查=frozenset(('UNCHECKED','CANNOT_BE_MERGED_RECHECK'))


class 状态工具:
    '合并请求节点上是否还要再打一次合并检查'

    @staticmethod
    def 需要合并检查(节点:dict)->bool:
        'GitLab 自变更后还没重算冲突时为真'
        枚举=节点.get('mergeStatusEnum')
        return 枚举 is not None and 枚举 in 未检查
