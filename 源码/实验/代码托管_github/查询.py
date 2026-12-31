'GitHub GraphQL 文档，以及把响应收成与提供方无关的结果'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,re
lazy from datetime import datetime,timezone
lazy from ..代码托管 import 变更请求键工具,托管失败,托管不可用,托管找不到

__all__=['检查查询','头查询','拉取请求字段','查询校验工具']

检查字段=(
    'pageInfo { hasNextPage endCursor }\n'
    '  nodes {\n'
    '    __typename\n'
    '    ... on CheckRun {\n'
    '      id databaseId name status conclusion detailsUrl startedAt completedAt\n'
    '      checkSuite { app { id } workflowRun { event workflow { id name } } }\n'
    '    }\n'
    '    ... on StatusContext { context state targetUrl createdAt }\n'
    '  }'
)
拉取请求字段=(
    'number url title state isDraft updatedAt closedAt\n'
    '  author { login }\n'
    '  headRefName headRefOid baseRefName additions deletions mergeable mergeStateStatus reviewDecision\n'
    '  reviewThreads(first: 100) { nodes { isResolved } }\n'
    '  commits(last: 1) { nodes { commit { statusCheckRollup { id state contexts(first: 100) {\n'
    '    '+检查字段+'\n'
    '  } } } } }'
)
检查查询=(
    'query($id: ID!, $cursor: String!) {\n'
    '  node(id: $id) { ... on StatusCheckRollup { contexts(first: 100, after: $cursor) { '+检查字段+' } } }\n'
    '}'
)
头查询=(
    'query($owner: String!, $name: String!, $branch: String!) {\n'
    '  repository(owner: $owner, name: $name) {\n'
    '    defaultBranchRef { name }\n'
    '    pullRequests(headRefName: $branch, states: OPEN, first: 20, orderBy: { field: CREATED_AT, direction: DESC }) { nodes { number isCrossRepository } }\n'
    '  }\n'
    '}'
)
仓库字段='squashMergeAllowed mergeCommitAllowed rebaseMergeAllowed viewerPermission viewerDefaultMergeMethod'
日期时间正则=re.compile(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})$')
现在可合并=frozenset(('CLEAN','HAS_HOOKS','UNSTABLE'))
可合并权限=frozenset(('ADMIN','MAINTAIN','WRITE'))
合并方式表=(
    {'method':'squash','allowed':'squashMergeAllowed','name':'SQUASH'},
    {'method':'merge','allowed':'mergeCommitAllowed','name':'MERGE'},
    {'method':'rebase','allowed':'rebaseMergeAllowed','name':'REBASE'},
)

class 查询校验工具:
    'GitHub GraphQL 字段校验、检查页与快照映射'
    @staticmethod
    def 有查询字段(体:object)->bool:
        '对象带 GraphQL 的 data 或 errors 时为真。字段对不对留给后面的映射'
        return isinstance(体,dict) and ('data' in 体 or 'errors' in 体)

    @staticmethod
    def 要字符串(候选:object)->str:
        '必须是字符串'
        if not isinstance(候选,str):
            raise ValueError('不是字符串')
        return 候选

    @staticmethod
    def 要可空字符串(候选:object)->str|None:
        'null 或字符串'
        if 候选 is None:
            return None
        return 查询校验工具.要字符串(候选)

    @staticmethod
    def 要布尔(候选:object)->bool:
        '必须是布尔。整数 0 和 1 不算'
        if not isinstance(候选,bool):
            raise ValueError('不是布尔')
        return 候选

    @staticmethod
    def 要非负整数(候选:object)->int:
        '必须是非负整数。布尔不算'
        if type(候选) is not int or 候选<0:
            raise ValueError('不是非负整数')
        return 候选

    @staticmethod
    def 读检查页(候选:object)->dict:
        '一页检查上下文。节点先原样留下，逐条校验放到快照里'
        if not isinstance(候选,dict):
            raise ValueError('检查页不是对象')
        页信息=候选['pageInfo']
        if not isinstance(页信息,dict) or not isinstance(页信息.get('hasNextPage'),bool):
            raise ValueError('页信息不完整')
        游标=页信息['endCursor']
        if 游标 is not None and not isinstance(游标,str):
            raise ValueError('endCursor 不是字符串')
        if 'endCursor' not in 页信息 or not isinstance(候选.get('nodes'),list):
            raise ValueError('检查页缺少字段')
        return {'pageInfo':{'hasNextPage':页信息['hasNextPage'],'endCursor':游标},'nodes':list(候选['nodes'])}

    @staticmethod
    def 转json(候选:object)->str:
        '紧凑 JSON，键的顺序跟插入顺序走'
        return json.dumps(候选,ensure_ascii=False,separators=(',',':'))

    @staticmethod
    def 留下(最新:dict,检查键:str,顺序:int,检查:dict):
        '同一键只留顺序更大的一条。先出现的键保持原来的位置'
        先前=最新.get(检查键)
        if 先前 is None or 顺序>先前['order']:
            最新[检查键]={'order':顺序,'check':检查}

    @staticmethod
    def 映射快照响应(体:object,查询:dict,读检查:可调用|None=None)->dict:
        """每个别名一条快照或失败。
        路径上的错误只打到对应仓库或拉取请求，没有路径的错误打到还没结果的目标。
        不传读检查时只留第一页，并标出是否被截断"""
        #响应解不开时，每个目标都记成不可用
        结果={}
        解析=None
        if 查询校验工具.有查询字段(体):
            数据=体['data'] if 'data' in 体 else None
            能用=True
            if 'data' in 体 and 数据 is not None:
                if not isinstance(数据,dict):
                    能用=False
                else:
                    for 候选 in 数据.values():
                        if 候选 is not None and not isinstance(候选,dict):
                            能用=False
                            break
            错误=None
            if 能用 and 'errors' in 体:
                if not isinstance(体['errors'],list):
                    能用=False
                else:
                    try:
                        错误=[]
                        for 错误项 in 体['errors']:
                            if not isinstance(错误项,dict) or not isinstance(错误项.get('message'),str):
                                能用=False
                                break
                            if 'type' in 错误项 and not isinstance(错误项['type'],str):
                                能用=False
                                break
                            if 'path' not in 错误项:
                                路径=None
                            else:
                                路径=错误项['path']
                                if not isinstance(路径,list):
                                    raise ValueError('path 不是列表')
                                for 段 in 路径:
                                    if type(段) is not int and not isinstance(段,str):
                                        raise ValueError('path 段类型不对')
                            错误.append({'type':错误项.get('type'),'path':路径,'message':错误项['message']})
                    except (TypeError,ValueError):
                        能用=False
            if 能用:
                解析={'data':数据,'errors':错误}
        仓库别名集={别名.split('.',1)[0] for 别名 in 查询['targets']}
        for 别名,引用 in 查询['targets'].items():
            请求键=变更请求键工具.变更请求键(引用)
            if 解析 is None:
                结果[请求键]=托管不可用('GitHub 响应不符合预期')
                continue
            仓库别名,拉取别名=别名.split('.',1)
            错误=None
            错误表=解析['errors'] or []
            for 错误项 in 错误表:
                路径=错误项.get('path')
                if isinstance(路径,list) and len(路径)>=1 and 路径[0]==仓库别名 and (len(路径)==1 or 路径[1]==拉取别名):
                    错误=错误项
                    break
            if 错误 is None:
                for 错误项 in 错误表:
                    路径=错误项.get('path')
                    if not isinstance(路径,list) or len(路径)==0 or str(路径[0]) not in 仓库别名集:
                        错误=错误项
                        break
            数据=解析['data']
            仓库值=数据.get(仓库别名) if isinstance(数据,dict) else None
            原始=仓库值[拉取别名] if isinstance(仓库值,dict) and 拉取别名 in 仓库值 else None
            try:
                节点=查询校验工具.读拉取请求(原始)
            except (TypeError,ValueError,KeyError):
                节点=None
            设置=None
            if isinstance(仓库值,dict):
                if isinstance(仓库值,dict):
                    try:
                        权限=仓库值['viewerPermission']
                        if 权限 is not None:
                            权限=查询校验工具.要字符串(权限)
                        设置={
                            'squashMergeAllowed':查询校验工具.要布尔(仓库值['squashMergeAllowed']),
                            'mergeCommitAllowed':查询校验工具.要布尔(仓库值['mergeCommitAllowed']),
                            'rebaseMergeAllowed':查询校验工具.要布尔(仓库值['rebaseMergeAllowed']),
                            'viewerPermission':权限,
                            'viewerDefaultMergeMethod':查询校验工具.要字符串(仓库值['viewerDefaultMergeMethod']),
                        }
                    except (TypeError,ValueError,KeyError):
                        设置=None
            if 节点 is not None:
                汇总=None
                if len(节点['commits']['nodes'])>0:
                    汇总=节点['commits']['nodes'][0]['commit']['statusCheckRollup']
                if 汇总 is not None:
                    #按游标翻页；游标不前进或这一页失败就停在这条目标上
                    游标集=set()
                    while 读检查 is not None and 汇总['contexts']['pageInfo']['hasNextPage']:
                        游标=汇总['contexts']['pageInfo']['endCursor']
                        if 游标 is None or 游标 in 游标集:
                            结果[请求键]=托管不可用('GitHub 检查分页没有前进')
                            break
                        游标集.add(游标)
                        下一=读检查(汇总['id'],游标)
                        if not 下一['ok']:
                            结果[请求键]=下一['failure']
                            break
                        汇总['contexts']['nodes'].extend(下一['page']['nodes'])
                        汇总['contexts']['pageInfo']=下一['page']['pageInfo']
                if 请求键 not in 结果:
                    结果[请求键]=查询校验工具.转快照(引用,节点,设置)
            elif 错误 is not None:
                种类=托管找不到 if 错误.get('type')=='NOT_FOUND' else 托管不可用
                结果[请求键]=种类(错误['message'])
            elif 原始 is None:
                结果[请求键]=托管找不到('找不到拉取请求')
            else:
                结果[请求键]=托管不可用('拉取请求字段不符合预期')
        return 结果

    @staticmethod
    def 读拉取请求(候选:object)->dict:
        '按快照查询选出的字段校验一个拉取请求'
        #作者、状态和讨论先校验
        if not isinstance(候选,dict):
            raise ValueError('拉取请求不是对象')
        作者=候选['author']
        登录=None
        if 作者 is not None:
            if not isinstance(作者,dict):
                raise ValueError('作者不是对象')
            登录=查询校验工具.要字符串(作者['login'])
        状态=候选['state']
        if 状态 not in ('OPEN','CLOSED','MERGED'):
            raise ValueError('状态不在枚举里')
        线程=候选['reviewThreads']
        if not isinstance(线程,dict) or not isinstance(线程.get('nodes'),list):
            raise ValueError('评审讨论不是对象')
        讨论=[]
        for 讨论项 in 线程['nodes']:
            if not isinstance(讨论项,dict):
                raise ValueError('讨论不是对象')
            讨论.append({'isResolved':查询校验工具.要布尔(讨论项['isResolved'])})
        #提交上的检查汇总校验完再交回
        提交=候选['commits']
        if not isinstance(提交,dict) or not isinstance(提交.get('nodes'),list):
            raise ValueError('提交不是对象')
        提交节点=[]
        for 提交项 in 提交['nodes']:
            if not isinstance(提交项,dict) or not isinstance(提交项.get('commit'),dict):
                raise ValueError('提交节点不是对象')
            汇总候选=提交项['commit']['statusCheckRollup']
            if 汇总候选 is None:
                汇总=None
            else:
                if not isinstance(汇总候选,dict):
                    raise ValueError('汇总不是对象')
                汇总={'id':查询校验工具.要字符串(汇总候选['id']),'state':查询校验工具.要字符串(汇总候选['state']),'contexts':查询校验工具.读检查页(汇总候选['contexts'])}
            提交节点.append({'commit':{'statusCheckRollup':汇总}})
        评审结论值=候选['reviewDecision']
        if 评审结论值 is not None:
            评审结论值=查询校验工具.要字符串(评审结论值)
        return {
            'url':查询校验工具.要字符串(候选['url']),
            'title':查询校验工具.要字符串(候选['title']),
            'state':状态,
            'isDraft':查询校验工具.要布尔(候选['isDraft']),
            'updatedAt':查询校验工具.要字符串(候选['updatedAt']),
            'closedAt':查询校验工具.要可空字符串(候选['closedAt']),
            'author':None if 登录 is None else {'login':登录},
            'headRefName':查询校验工具.要字符串(候选['headRefName']),
            'headRefOid':查询校验工具.要字符串(候选['headRefOid']),
            'baseRefName':查询校验工具.要字符串(候选['baseRefName']),
            'additions':查询校验工具.要非负整数(候选['additions']),
            'deletions':查询校验工具.要非负整数(候选['deletions']),
            'mergeable':查询校验工具.要字符串(候选['mergeable']),
            'mergeStateStatus':查询校验工具.要字符串(候选['mergeStateStatus']),
            'reviewDecision':评审结论值,
            'reviewThreads':{'nodes':讨论},
            'commits':{'nodes':提交节点},
        }

    @staticmethod
    def 转快照(引用:dict,节点:dict,设置:dict|None)->dict|托管失败:
        '把一个拉取请求节点收成快照。已知检查字段畸形时改为不可用，以免公布偏小的计数'
        #同名检查只留较新的一条；认得出的类型却字段畸形就不可用
        汇总=None
        if len(节点['commits']['nodes'])>0:
            汇总=节点['commits']['nodes'][0]['commit']['statusCheckRollup']
        最新={}
        有未知=False
        节点表=[] if 汇总 is None else 汇总['contexts']['nodes']
        for 上下文项 in 节点表:
            try:
                if not isinstance(上下文项,dict) or 上下文项.get('__typename')!='CheckRun':
                    raise ValueError('不是检查运行')
                套件=上下文项['checkSuite']
                if 套件 is not None:
                    if not isinstance(套件,dict):
                        raise ValueError('检查套件不是对象')
                    应用=套件['app']
                    if 应用 is not None:
                        if not isinstance(应用,dict):
                            raise ValueError('应用不是对象')
                        应用={'id':查询校验工具.要字符串(应用['id'])}
                    工作流运行=套件['workflowRun']
                    if 工作流运行 is not None:
                        if not isinstance(工作流运行,dict):
                            raise ValueError('工作流运行不是对象')
                        工作流=工作流运行['workflow']
                        if not isinstance(工作流,dict):
                            raise ValueError('工作流不是对象')
                        工作流运行={
                            'event':查询校验工具.要字符串(工作流运行['event']),
                            'workflow':{'id':查询校验工具.要字符串(工作流['id']),'name':查询校验工具.要字符串(工作流['name'])},
                        }
                    套件={'app':应用,'workflowRun':工作流运行}
                数据库=上下文项['databaseId']
                if 数据库 is not None:
                    数据库=查询校验工具.要非负整数(数据库)
                运行={
                    'id':查询校验工具.要字符串(上下文项['id']),
                    'databaseId':数据库,
                    'name':查询校验工具.要字符串(上下文项['name']),
                    'status':查询校验工具.要字符串(上下文项['status']),
                    'conclusion':查询校验工具.要可空字符串(上下文项['conclusion']),
                    'detailsUrl':查询校验工具.要可空字符串(上下文项['detailsUrl']),
                    'startedAt':查询校验工具.要可空字符串(上下文项['startedAt']),
                    'completedAt':查询校验工具.要可空字符串(上下文项['completedAt']),
                    'checkSuite':套件,
                }
            except (TypeError,ValueError,KeyError):
                运行=None
            if 运行 is not None:
                套件=运行['checkSuite']
                工作流=None if 套件 is None else 套件['workflowRun']
                if 运行['databaseId'] is None:
                    检查键=查询校验工具.转json(['unranked-run',运行['id']])
                    顺序=0
                else:
                    应用标识=None if 套件 is None or 套件['app'] is None else 套件['app']['id']
                    工作流标识=None if 工作流 is None else 工作流['workflow']['id']
                    事件=None if 工作流 is None else 工作流['event']
                    检查键=查询校验工具.转json(['run',运行['name'],应用标识,工作流标识,事件])
                    顺序=运行['databaseId']
                工作流名=None if 工作流 is None else 工作流['workflow']['name']
                if 运行['status']!='COMPLETED':
                    运行状态='pending'
                elif 运行['conclusion']=='SUCCESS':
                    运行状态='success'
                elif 运行['conclusion'] in ('ACTION_REQUIRED','FAILURE','TIMED_OUT','STARTUP_FAILURE'):
                    运行状态='failure'
                elif 运行['conclusion']=='CANCELLED':
                    运行状态='cancelled'
                elif 运行['conclusion']=='SKIPPED':
                    运行状态='skipped'
                elif 运行['conclusion']=='NEUTRAL':
                    运行状态='neutral'
                else:
                    运行状态='pending'
                查询校验工具.留下(最新,检查键,顺序,{
                    'name':运行['name'],
                    'state':运行状态,
                    'url':运行['detailsUrl'],
                    'workflow':工作流名,
                    'startedAt':运行['startedAt'],
                    'completedAt':运行['completedAt'],
                })
                continue
            try:
                if not isinstance(上下文项,dict) or 上下文项.get('__typename')!='StatusContext':
                    raise ValueError('不是状态上下文')
                创建=查询校验工具.要字符串(上下文项['createdAt'])
                if 日期时间正则.fullmatch(创建) is None:
                    raise ValueError('创建时间不是 ISO 日期时间')
                状态项={
                    'context':查询校验工具.要字符串(上下文项['context']),
                    'state':查询校验工具.要字符串(上下文项['state']),
                    'targetUrl':查询校验工具.要可空字符串(上下文项['targetUrl']),
                    'createdAt':创建,
                }
            except (TypeError,ValueError,KeyError):
                状态项=None
            if 状态项 is not None:
                归一=状态项['createdAt'][:-1]+'+00:00' if 状态项['createdAt'].endswith('Z') else 状态项['createdAt']
                时刻=datetime.fromisoformat(归一)
                if 时刻.tzinfo is None:
                    时刻=时刻.replace(tzinfo=timezone.utc)
                差=时刻-datetime(1970,1,1,tzinfo=timezone.utc)
                毫秒=差.days*86400000+差.seconds*1000+差.microseconds//1000
                if 状态项['state']=='SUCCESS':
                    上下文状态='success'
                elif 状态项['state'] in ('FAILURE','ERROR'):
                    上下文状态='failure'
                else:
                    上下文状态='pending'
                查询校验工具.留下(最新,查询校验工具.转json(['status',状态项['context']]),毫秒,{
                    'name':状态项['context'],
                    'state':上下文状态,
                    'url':状态项['targetUrl'],
                    'workflow':None,
                    'startedAt':None,
                    'completedAt':None,
                })
            elif isinstance(上下文项,dict) and 上下文项.get('__typename') in ('CheckRun','StatusContext'):
                return 托管不可用('GitHub 检查字段不符合预期')
            else:
                有未知=True
        #有截断或未知项时用汇总状态，否则按失败、等待、成功
        检查表=[检查项['check'] for 检查项 in 最新.values()]
        截断=False if 汇总 is None else bool(汇总['contexts']['pageInfo']['hasNextPage'])
        if 截断 or 有未知 or len(检查表)==0:
            汇总状态=None if 汇总 is None else 汇总['state']
            if 汇总状态 is None:
                总览='none'
            elif 汇总状态=='SUCCESS':
                总览='success'
            elif 汇总状态 in ('FAILURE','ERROR'):
                总览='failure'
            else:
                总览='pending'
        elif any(检查项['state'] in ('failure','cancelled') for 检查项 in 检查表):
            总览='failure'
        elif any(检查项['state']=='pending' for 检查项 in 检查表):
            总览='pending'
        else:
            总览='success'
        #未解决讨论和查看者权限一起写进快照
        未解决=0
        for 讨论 in 节点['reviewThreads']['nodes']:
            if not 讨论['isResolved']:
                未解决+=1
        权限='' if 设置 is None or 设置['viewerPermission'] is None else 设置['viewerPermission']
        if 节点['state']=='OPEN':
            变更状态值='open'
        elif 节点['state']=='CLOSED':
            变更状态值='closed'
        else:
            变更状态值='merged'
        if 节点['mergeable']=='MERGEABLE':
            可合并性值='mergeable'
        elif 节点['mergeable']=='CONFLICTING':
            可合并性值='conflicting'
        else:
            可合并性值='unknown'
        if 设置 is None:
            合并方式值=[]
        else:
            允许=[方式项 for 方式项 in 合并方式表 if 设置[方式项['allowed']]]
            惯用=[方式项 for 方式项 in 允许 if 方式项['name']==设置['viewerDefaultMergeMethod']]
            其余=[方式项 for 方式项 in 允许 if 方式项 not in 惯用]
            合并方式值=[方式项['method'] for 方式项 in 惯用+其余]
        评审结论候选=节点['reviewDecision']
        if 评审结论候选=='APPROVED':
            评审结论值='approved'
        elif 评审结论候选=='CHANGES_REQUESTED':
            评审结论值='changes-requested'
        elif 评审结论候选=='REVIEW_REQUIRED':
            评审结论值='review-required'
        else:
            评审结论值='none'
        return {
            'ref':引用,
            'url':节点['url'],
            'title':节点['title'],
            'state':变更状态值,
            'draft':节点['isDraft'],
            'author':None if 节点['author'] is None else 节点['author']['login'],
            'headBranch':节点['headRefName'],
            'headSha':节点['headRefOid'],
            'baseBranch':节点['baseRefName'],
            'additions':节点['additions'],
            'deletions':节点['deletions'],
            'mergeability':可合并性值,
            'mergeReady':设置 is not None and 权限 in 可合并权限 and 节点['state']=='OPEN' and not 节点['isDraft'] and 节点['mergeStateStatus'] in 现在可合并,
            'mergeMethods':合并方式值,
            'reviewDecision':评审结论值,
            'checks':检查表,
            'checksRollup':总览,
            'checksTruncated':截断,
            'unresolvedThreads':未解决,
            'updatedAt':节点['updatedAt'],
            'closedAt':节点['closedAt'],
        }
