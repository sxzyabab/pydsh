'GitHub GraphQL 文档，以及把响应收成与提供方无关的结果'
from __future__ import annotations
from collections.abc import Callable as 可调用
import json,re
from datetime import datetime,timezone
from ..代码托管 import 变更请求键,托管失败,托管不可用,托管找不到
from .网址 import 核对仓库

__all__=['有查询字段','检查查询','头查询','快照查询','映射快照响应','映射检查页','映射头响应']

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

def 有查询字段(体:object)->bool:
    '对象带 GraphQL 的 data 或 errors 时为真。字段对不对留给后面的映射'
    return isinstance(体,dict) and ('data' in 体 or 'errors' in 体)

def 要字符串(候选:object)->str:
    '必须是字符串'
    if not isinstance(候选,str):
        raise ValueError('不是字符串')
    return 候选

def 要可空字符串(候选:object)->str|None:
    'null 或字符串'
    if 候选 is None:
        return None
    return 要字符串(候选)

def 要布尔(候选:object)->bool:
    '必须是布尔。整数 0 和 1 不算'
    if not isinstance(候选,bool):
        raise ValueError('不是布尔')
    return 候选

def 要非负整数(候选:object)->int:
    '必须是非负整数。布尔不算'
    if type(候选) is not int or 候选<0:
        raise ValueError('不是非负整数')
    return 候选

def 读检查套件(候选:object)->dict:
    '校验检查套件。应用和工作流运行都可以缺席'
    if not isinstance(候选,dict):
        raise ValueError('检查套件不是对象')
    应用=候选['app']
    if 应用 is not None:
        if not isinstance(应用,dict):
            raise ValueError('应用不是对象')
        应用={'id':要字符串(应用['id'])}
    工作流运行=候选['workflowRun']
    if 工作流运行 is not None:
        if not isinstance(工作流运行,dict):
            raise ValueError('工作流运行不是对象')
        工作流=工作流运行['workflow']
        if not isinstance(工作流,dict):
            raise ValueError('工作流不是对象')
        工作流运行={
            'event':要字符串(工作流运行['event']),
            'workflow':{'id':要字符串(工作流['id']),'name':要字符串(工作流['name'])},
        }
    return {'app':应用,'workflowRun':工作流运行}

def 读检查运行(候选:object)->dict:
    'CheckRun 字段齐全时返回规范化结果'
    if not isinstance(候选,dict) or 候选.get('__typename')!='CheckRun':
        raise ValueError('不是检查运行')
    套件=候选['checkSuite']
    if 套件 is not None:
        套件=读检查套件(套件)
    数据库=候选['databaseId']
    if 数据库 is not None:
        数据库=要非负整数(数据库)
    return {
        'id':要字符串(候选['id']),
        'databaseId':数据库,
        'name':要字符串(候选['name']),
        'status':要字符串(候选['status']),
        'conclusion':要可空字符串(候选['conclusion']),
        'detailsUrl':要可空字符串(候选['detailsUrl']),
        'startedAt':要可空字符串(候选['startedAt']),
        'completedAt':要可空字符串(候选['completedAt']),
        'checkSuite':套件,
    }

def 读状态上下文(候选:object)->dict:
    'StatusContext 的创建时间必须是 ISO 日期时间'
    if not isinstance(候选,dict) or 候选.get('__typename')!='StatusContext':
        raise ValueError('不是状态上下文')
    创建=要字符串(候选['createdAt'])
    if 日期时间正则.fullmatch(创建) is None:
        raise ValueError('创建时间不是 ISO 日期时间')
    return {
        'context':要字符串(候选['context']),
        'state':要字符串(候选['state']),
        'targetUrl':要可空字符串(候选['targetUrl']),
        'createdAt':创建,
    }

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

def 读汇总(候选:object)->dict|None:
    '一次提交上的检查汇总。没有汇总时为 None'
    if 候选 is None:
        return None
    if not isinstance(候选,dict):
        raise ValueError('汇总不是对象')
    return {'id':要字符串(候选['id']),'state':要字符串(候选['state']),'contexts':读检查页(候选['contexts'])}

def 解析拉取请求(候选:object)->dict|None:
    '拉取请求字段齐全时返回规范化节点，否则 None'
    try:
        return 读拉取请求(候选)
    except (TypeError,ValueError,KeyError):
        return None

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
        登录=要字符串(作者['login'])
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
        讨论.append({'isResolved':要布尔(讨论项['isResolved'])})
    #提交上的检查汇总校验完再交回
    提交=候选['commits']
    if not isinstance(提交,dict) or not isinstance(提交.get('nodes'),list):
        raise ValueError('提交不是对象')
    提交节点=[]
    for 提交项 in 提交['nodes']:
        if not isinstance(提交项,dict) or not isinstance(提交项.get('commit'),dict):
            raise ValueError('提交节点不是对象')
        提交节点.append({'commit':{'statusCheckRollup':读汇总(提交项['commit']['statusCheckRollup'])}})
    评审结论=候选['reviewDecision']
    if 评审结论 is not None:
        评审结论=要字符串(评审结论)
    return {
        'url':要字符串(候选['url']),
        'title':要字符串(候选['title']),
        'state':状态,
        'isDraft':要布尔(候选['isDraft']),
        'updatedAt':要字符串(候选['updatedAt']),
        'closedAt':要可空字符串(候选['closedAt']),
        'author':None if 登录 is None else {'login':登录},
        'headRefName':要字符串(候选['headRefName']),
        'headRefOid':要字符串(候选['headRefOid']),
        'baseRefName':要字符串(候选['baseRefName']),
        'additions':要非负整数(候选['additions']),
        'deletions':要非负整数(候选['deletions']),
        'mergeable':要字符串(候选['mergeable']),
        'mergeStateStatus':要字符串(候选['mergeStateStatus']),
        'reviewDecision':评审结论,
        'reviewThreads':{'nodes':讨论},
        'commits':{'nodes':提交节点},
    }

def 读仓库设置(候选:object)->dict|None:
    '合并设置可读时返回它，缺字段或类型不对时返回 None'
    if not isinstance(候选,dict):
        return None
    try:
        权限=候选['viewerPermission']
        if 权限 is not None:
            权限=要字符串(权限)
        return {
            'squashMergeAllowed':要布尔(候选['squashMergeAllowed']),
            'mergeCommitAllowed':要布尔(候选['mergeCommitAllowed']),
            'rebaseMergeAllowed':要布尔(候选['rebaseMergeAllowed']),
            'viewerPermission':权限,
            'viewerDefaultMergeMethod':要字符串(候选['viewerDefaultMergeMethod']),
        }
    except (TypeError,ValueError,KeyError):
        return None

def 解析路径(错误项:dict)->list|None:
    '错误上的 path。缺席是 None，null 或类型不对则整份响应无效'
    if 'path' not in 错误项:
        return None
    路径=错误项['path']
    if not isinstance(路径,list):
        raise ValueError('path 不是列表')
    for 段 in 路径:
        if type(段) is not int and not isinstance(段,str):
            raise ValueError('path 段类型不对')
    return 路径

def 解析响应(体:object)->dict|None:
    '带 data 或 errors 且结构能用时返回它们，否则 None'
    if not 有查询字段(体):
        return None
    数据=体['data'] if 'data' in 体 else None
    if 'data' in 体 and 数据 is not None:
        if not isinstance(数据,dict):
            return None
        for 候选 in 数据.values():
            if 候选 is not None and not isinstance(候选,dict):
                return None
    错误=None
    if 'errors' in 体:
        if not isinstance(体['errors'],list):
            return None
        try:
            错误=[]
            for 错误项 in 体['errors']:
                if not isinstance(错误项,dict) or not isinstance(错误项.get('message'),str):
                    return None
                if 'type' in 错误项 and not isinstance(错误项['type'],str):
                    return None
                错误.append({'type':错误项.get('type'),'path':解析路径(错误项),'message':错误项['message']})
        except (TypeError,ValueError):
            return None
    return {'data':数据,'errors':错误}

def 快照查询(引用表:list)->dict:
    '把同一宿主上的变更请求收成一条查询。主人、名字和编号先校验再内联'
    仓库表={}
    for 引用 in 引用表:
        仓库=核对仓库(引用)
        身份=(仓库['owner']+'/'+仓库['name']).lower()
        条目=仓库表.get(身份)
        if 条目 is None:
            条目={'repository':引用['repository'],'numbers':{}}
            仓库表[身份]=条目
        if 引用['number'] not in 条目['numbers']:
            条目['numbers'][引用['number']]=引用
    目标={}
    字段=[]
    for 序号,条目 in enumerate(仓库表.values()):
        拉取=[]
        仓库=条目['repository']
        for 子序号,(编号,引用) in enumerate(条目['numbers'].items()):
            拉取.append('p'+str(子序号)+': pullRequest(number: '+str(int(编号))+') { ...ChangeRequestFields }')
            目标['r'+str(序号)+'.p'+str(子序号)]=引用
        主人引文=json.dumps(仓库['owner'],ensure_ascii=False)
        名称引文=json.dumps(仓库['name'],ensure_ascii=False)
        字段.append(
            'r'+str(序号)+': repository(owner: '+主人引文+', name: '+名称引文+') { '
            +仓库字段+' '+' '.join(拉取)+' }'
        )
    文档='query { '+' '.join(字段)+' }\nfragment ChangeRequestFields on PullRequest { '+拉取请求字段+' }'
    return {'document':文档,'targets':目标}

def 找错误(错误表:list,仓库别名:str,拉取别名:str,仓库别名集:set)->dict|None:
    '先找打在这个别名上的错误，再找没有路径或路径不属于本查询仓库的错误'
    for 错误项 in 错误表:
        路径=错误项.get('path')
        if isinstance(路径,list) and len(路径)>=1 and 路径[0]==仓库别名 and (len(路径)==1 or 路径[1]==拉取别名):
            return 错误项
    for 错误项 in 错误表:
        路径=错误项.get('path')
        if not isinstance(路径,list) or len(路径)==0 or str(路径[0]) not in 仓库别名集:
            return 错误项
    return None

def 映射快照响应(体:object,查询:dict,读检查:可调用|None=None)->dict:
    """每个别名一条快照或失败。
    路径上的错误只打到对应仓库或拉取请求，没有路径的错误打到还没结果的目标。
    不传读检查时只留第一页，并标出是否被截断"""
    #响应解不开时，每个目标都记成不可用
    结果={}
    解析=解析响应(体)
    仓库别名集={别名.split('.',1)[0] for 别名 in 查询['targets']}
    for 别名,引用 in 查询['targets'].items():
        请求键=变更请求键(引用)
        if 解析 is None:
            结果[请求键]=托管不可用('GitHub 响应不符合预期')
            continue
        仓库别名,拉取别名=别名.split('.',1)
        错误=找错误(解析['errors'] or [],仓库别名,拉取别名,仓库别名集)
        数据=解析['data']
        仓库值=数据.get(仓库别名) if isinstance(数据,dict) else None
        原始=仓库值[拉取别名] if isinstance(仓库值,dict) and 拉取别名 in 仓库值 else None
        节点=解析拉取请求(原始)
        设置=读仓库设置(仓库值) if isinstance(仓库值,dict) else None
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
                结果[请求键]=转快照(引用,节点,设置)
        elif 错误 is not None:
            种类=托管找不到 if 错误.get('type')=='NOT_FOUND' else 托管不可用
            结果[请求键]=种类(错误['message'])
        elif 原始 is None:
            结果[请求键]=托管找不到('找不到拉取请求')
        else:
            结果[请求键]=托管不可用('拉取请求字段不符合预期')
    return 结果

def 读检查页响应(体:object)->dict:
    '续页响应。结构不对则抛出'
    if not isinstance(体,dict):
        raise ValueError('响应不是对象')
    错误=[]
    if 'errors' in 体:
        if not isinstance(体['errors'],list):
            raise ValueError('errors 不是列表')
        for 错误项 in 体['errors']:
            if not isinstance(错误项,dict) or not isinstance(错误项.get('message'),str):
                raise ValueError('错误没有 message')
            错误.append({'message':错误项['message']})
    节点=None
    if 'data' in 体 and 体['data'] is not None:
        数据=体['data']
        if not isinstance(数据,dict) or 'node' not in 数据:
            raise ValueError('data 不完整')
        if 数据['node'] is not None:
            if not isinstance(数据['node'],dict):
                raise ValueError('node 不是对象')
            节点={'contexts':读检查页(数据['node']['contexts'])}
    return {'errors':错误,'node':节点}

def 映射检查页(体:object)->dict:
    '续页必须完整。带错误或字段缺失时返回不可用，不收下半页'
    try:
        解析=读检查页响应(体)
    except (TypeError,ValueError,KeyError):
        return {'ok':False,'failure':托管不可用('GitHub 检查页不符合预期')}
    if 解析['errors']:
        return {'ok':False,'failure':托管不可用(解析['errors'][0]['message'])}
    if 解析['node'] is None:
        return {'ok':False,'failure':托管不可用('GitHub 检查页不可用')}
    return {'ok':True,'page':解析['node']['contexts']}

def 解析头(体:object)->dict|None:
    '头分支查询能用时返回仓库节点，否则 None'
    if not isinstance(体,dict) or not isinstance(体.get('data'),dict) or 'repository' not in 体['data']:
        return None
    仓库=体['data']['repository']
    if 仓库 is None:
        return {'repository':None}
    if not isinstance(仓库,dict) or 'defaultBranchRef' not in 仓库 or 'pullRequests' not in 仓库:
        return None
    默认=仓库['defaultBranchRef']
    if 默认 is not None:
        if not isinstance(默认,dict) or not isinstance(默认.get('name'),str):
            return None
        默认={'name':默认['name']}
    拉取=仓库['pullRequests']
    if not isinstance(拉取,dict) or not isinstance(拉取.get('nodes'),list):
        return None
    节点=[]
    for 拉取项 in 拉取['nodes']:
        if not isinstance(拉取项,dict) or type(拉取项.get('number')) is not int or not isinstance(拉取项.get('isCrossRepository'),bool):
            return None
        节点.append({'number':拉取项['number'],'isCrossRepository':拉取项['isCrossRepository']})
    return {'repository':{'defaultBranchRef':默认,'pullRequests':{'nodes':节点}}}

def 映射头响应(体:object,仓库:dict,分支:str)->list:
    '同一仓库里、头为该分支的打开拉取请求。默认分支返回空列表。仓库不可见或响应畸形则抛出'
    解析=解析头(体)
    if 解析 is None:
        raise RuntimeError('forge-github：GitHub 对 head 分支查找的响应不符合预期')
    找到=解析['repository']
    if 找到 is None:
        raise RuntimeError('forge-github：仓库 '+仓库['owner']+'/'+仓库['name']+' 不可见')
    默认=找到['defaultBranchRef']
    if 默认 is not None and 默认['name']==分支:
        return []
    结果=[]
    for 节点 in 找到['pullRequests']['nodes']:
        if not 节点['isCrossRepository']:
            结果.append({'repository':仓库,'number':节点['number']})
    return 结果

def 转json(候选:object)->str:
    '紧凑 JSON，键的顺序跟插入顺序走'
    return json.dumps(候选,ensure_ascii=False,separators=(',',':'))

def 解析时刻(文本:str)->int:
    'ISO 时间换成距纪元的毫秒，用来在同名状态里留较新的一条'
    归一=文本[:-1]+'+00:00' if 文本.endswith('Z') else 文本
    时刻=datetime.fromisoformat(归一)
    if 时刻.tzinfo is None:
        时刻=时刻.replace(tzinfo=timezone.utc)
    差=时刻-datetime(1970,1,1,tzinfo=timezone.utc)
    return 差.days*86400000+差.seconds*1000+差.microseconds//1000

def 检查运行状态(状态:str,结论:str|None)->str:
    '没完成，以及结论缺失或认不出，都是 pending'
    if 状态!='COMPLETED':
        return 'pending'
    if 结论=='SUCCESS':
        return 'success'
    if 结论 in ('ACTION_REQUIRED','FAILURE','TIMED_OUT','STARTUP_FAILURE'):
        return 'failure'
    if 结论=='CANCELLED':
        return 'cancelled'
    if 结论=='SKIPPED':
        return 'skipped'
    if 结论=='NEUTRAL':
        return 'neutral'
    return 'pending'

def 状态上下文状态(状态:str)->str:
    'SUCCESS 为成功，FAILURE 和 ERROR 为失败，其余为 pending'
    if 状态=='SUCCESS':
        return 'success'
    if 状态 in ('FAILURE','ERROR'):
        return 'failure'
    return 'pending'

def 检查总览(状态:str|None)->str:
    '没有汇总是 none。认不出的汇总按 pending'
    if 状态 is None:
        return 'none'
    if 状态=='SUCCESS':
        return 'success'
    if 状态 in ('FAILURE','ERROR'):
        return 'failure'
    return 'pending'

def 可合并性(候选:str)->str:
    'MERGEABLE、CONFLICTING，其余为 unknown'
    if 候选=='MERGEABLE':
        return 'mergeable'
    if 候选=='CONFLICTING':
        return 'conflicting'
    return 'unknown'

def 评审结论(候选:str|None)->str:
    '没有结论时为 none'
    if 候选=='APPROVED':
        return 'approved'
    if 候选=='CHANGES_REQUESTED':
        return 'changes-requested'
    if 候选=='REVIEW_REQUIRED':
        return 'review-required'
    return 'none'

def 变更状态(状态:str)->str:
    'OPEN、CLOSED、MERGED 收成小写'
    if 状态=='OPEN':
        return 'open'
    if 状态=='CLOSED':
        return 'closed'
    return 'merged'

def 合并方式(设置:dict)->list:
    '仓库允许的方式，查看者的默认方式排在最前'
    允许=[方式项 for 方式项 in 合并方式表 if 设置[方式项['allowed']]]
    惯用=[方式项 for 方式项 in 允许 if 方式项['name']==设置['viewerDefaultMergeMethod']]
    其余=[方式项 for 方式项 in 允许 if 方式项 not in 惯用]
    return [方式项['method'] for 方式项 in 惯用+其余]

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
            运行=读检查运行(上下文项)
        except (TypeError,ValueError,KeyError):
            运行=None
        if 运行 is not None:
            套件=运行['checkSuite']
            工作流=None if 套件 is None else 套件['workflowRun']
            if 运行['databaseId'] is None:
                检查键=转json(['unranked-run',运行['id']])
                顺序=0
            else:
                应用标识=None if 套件 is None or 套件['app'] is None else 套件['app']['id']
                工作流标识=None if 工作流 is None else 工作流['workflow']['id']
                事件=None if 工作流 is None else 工作流['event']
                检查键=转json(['run',运行['name'],应用标识,工作流标识,事件])
                顺序=运行['databaseId']
            工作流名=None if 工作流 is None else 工作流['workflow']['name']
            留下(最新,检查键,顺序,{
                'name':运行['name'],
                'state':检查运行状态(运行['status'],运行['conclusion']),
                'url':运行['detailsUrl'],
                'workflow':工作流名,
                'startedAt':运行['startedAt'],
                'completedAt':运行['completedAt'],
            })
            continue
        try:
            状态项=读状态上下文(上下文项)
        except (TypeError,ValueError,KeyError):
            状态项=None
        if 状态项 is not None:
            留下(最新,转json(['status',状态项['context']]),解析时刻(状态项['createdAt']),{
                'name':状态项['context'],
                'state':状态上下文状态(状态项['state']),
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
        总览=检查总览(None if 汇总 is None else 汇总['state'])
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
    return {
        'ref':引用,
        'url':节点['url'],
        'title':节点['title'],
        'state':变更状态(节点['state']),
        'draft':节点['isDraft'],
        'author':None if 节点['author'] is None else 节点['author']['login'],
        'headBranch':节点['headRefName'],
        'headSha':节点['headRefOid'],
        'baseBranch':节点['baseRefName'],
        'additions':节点['additions'],
        'deletions':节点['deletions'],
        'mergeability':可合并性(节点['mergeable']),
        'mergeReady':设置 is not None and 权限 in 可合并权限 and 节点['state']=='OPEN' and not 节点['isDraft'] and 节点['mergeStateStatus'] in 现在可合并,
        'mergeMethods':[] if 设置 is None else 合并方式(设置),
        'reviewDecision':评审结论(节点['reviewDecision']),
        'checks':检查表,
        'checksRollup':总览,
        'checksTruncated':截断,
        'unresolvedThreads':未解决,
        'updatedAt':节点['updatedAt'],
        'closedAt':节点['closedAt'],
    }

def 留下(最新:dict,检查键:str,顺序:int,检查:dict):
    '同一键只留顺序更大的一条。先出现的键保持原来的位置'
    先前=最新.get(检查键)
    if 先前 is None or 顺序>先前['order']:
        最新[检查键]={'order':顺序,'check':检查}
