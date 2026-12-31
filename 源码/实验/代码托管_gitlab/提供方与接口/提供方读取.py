'GitLab 提供方的读取角色：合并请求快照、差异、提交、文件与评审线程'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,re,threading
lazy from urllib.parse import quote
lazy from ...代码托管 import (
    变更请求键工具,托管失败,托管要登录,托管过大,托管找不到,托管不可用,托管失败工具,
)
lazy from ..读取.差异 import 差异工具
lazy from ..读取.状态 import 轮询作业数,作业页大小,作业查询,状态工具,合并请求片段
lazy from ..支撑.并发池 import 并发池工具
lazy from ..支撑.网址 import 网址工具
lazy from ..写入与评审.评审 import 评审工具

__all__=['提供方读取']

关闭议题上限=25
头查找上限=20

class 提供方读取:
    'GitLab 提供方的读取角色，与 提供方写入 合成 gitlab提供方'
    def 从远端找仓库(自身,网址:str)->dict|None:
        文本=网址.strip()
        方案=re.fullmatch(r'https?://(?:[^@/]+@)?([^/:]+(?::[0-9]+)?)/(.+)',文本,re.I)
        if 方案 is None:
            方案=re.fullmatch(r'(?:ssh|git)://(?:[^@/]+@)?([^/:]+)(?::[0-9]+)?/(.+)',文本,re.I)
        复制=None if 方案 is not None else re.fullmatch(r'(?:[^@/:]+@)?([^/:]+):(?!//)(.+)',文本)
        匹配=方案 if 方案 is not None else 复制
        if 匹配 is None:
            位置=None
        else:
            路径=re.sub(r'\.git$','',re.sub(r'/+$','',匹配.group(2)),flags=re.I)
            位置=网址工具.定位(匹配.group(1),路径.split('/'))
        if 位置 is None or 位置['host'] not in 自身.已服务:
            return None
        return 网址工具.做成仓库(位置)

    def 从网址找变更请求(自身,网址:str)->dict|None:
        匹配=re.fullmatch(r'https?://([^/]+)/(.+?)/-/merge_requests/([0-9]+)(?:[/?#].*)?',网址.strip(),re.I)
        if 匹配 is None:
            解析=None
        else:
            宿主,路径,数字文本=匹配.group(1),匹配.group(2),匹配.group(3)
            编号=int(数字文本)
            解析=网址工具.定位(宿主,路径.split('/'))
            if 解析 is None or 编号<=0:
                解析=None
            else:
                解析=dict(解析)
                解析['number']=编号
        if 解析 is None or 解析['host'] not in 自身.已服务:
            return None
        return {'repository':网址工具.做成仓库(解析),'number':解析['number']}

    def 变更请求网址(自身,引用:dict)->str:
        仓库=引用['repository']
        return 'https://'+仓库['host']+'/'+仓库['owner']+'/'+仓库['name']+'/-/merge_requests/'+str(引用['number'])

    def 抓取(自身,引用表:list,信号:object=None)->dict:
        结果={}
        块表=[]
        按宿主={}
        for 引用 in 引用表:
            失败=自身.宿主失败(引用['repository']['host'])
            if 失败 is not None:
                结果[变更请求键工具.变更请求键(引用)]=失败
                continue
            按宿主.setdefault(引用['repository']['host'],[]).append(引用)
        for 一组 in 按宿主.values():
            大小=自身.限额.状态批大小
            for 起点 in range(0,len(一组),大小):
                块表.append(一组[起点:起点+大小])
        def 跑块(块:list):
            for 键,项 in 自身.状态(块,轮询作业数,信号).items():
                结果[键]=项
        并发池工具.并发执行(块表,自身.限额.最大并发请求,跑块)
        return 结果

    def 抓取检查(自身,引用:dict,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 失败
        return 自身.状态([引用],作业页大小,信号,True)[变更请求键工具.变更请求键(引用)]

    def 按头查找(自身,仓库:dict,分支:str,信号:object=None)->list:
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            raise RuntimeError(失败.消息)
        项目=quote(网址工具.核对项目({'repository':仓库,'number':1}),safe='')
        设置=自身.接口.rest(仓库['host'],'projects/'+项目,信号)
        列表=自身.接口.rest(
            仓库['host'],
            'projects/'+项目+'/merge_requests?state=opened&source_branch='+quote(分支,safe='')
            +'&order_by=created_at&sort=desc&per_page='+str(头查找上限),
            信号,
        )
        if not 设置['ok']:
            raise RuntimeError('forge-gitlab：查找 head 分支失败：'+设置['failure'].消息)
        if not 列表['ok']:
            raise RuntimeError('forge-gitlab：查找 head 分支失败：'+列表['failure'].消息)
        if not isinstance(设置['body'],dict) or not isinstance(列表['body'],list):
            raise RuntimeError('forge-gitlab：GitLab 对 head 分支查找的响应不符合预期')
        if 设置['body'].get('default_branch')==分支:
            return []
        结果=[]
        for 项 in 列表['body']:
            if not isinstance(项,dict):
                raise RuntimeError('forge-gitlab：GitLab 对 head 分支查找的响应不符合预期')
            if 项.get('source_project_id')==项.get('target_project_id'):
                结果.append({'repository':仓库,'number':项['iid']})
        return 结果

    def 就绪(自身,宿主:str,信号:object=None)->dict:
        失败=自身.宿主失败(宿主)
        if 失败 is not None:
            return {'state':'unavailable','message':失败.消息,'signIn':None}
        读=自身.接口.rest(宿主,'user',信号)
        if 读['ok']:
            return {'state':'ready','message':None,'signIn':None}
        if isinstance(读['failure'],托管要登录):
            return {'state':'unauthenticated','message':读['failure'].消息,'signIn':{'command':'glab auth login --hostname '+宿主}}
        return {'state':'unavailable','message':读['failure'].消息,'signIn':None}

    def 差异(自身,引用:dict,头提交:object,信号:object=None)->str|托管失败:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 失败
        if not 差异工具.是提交(头提交):
            raise RuntimeError('forge-gitlab：head 提交无效 '+json.dumps(头提交,ensure_ascii=False))
        版本=差异工具.最新版本(自身.接口,引用,头提交,信号)
        if isinstance(版本,托管失败):
            return 版本
        def 读文本(提交:str,路径:str)->str|托管失败:
            return 差异工具.文件文本(自身.接口,引用,提交,路径,信号)
        大小=版本.get('real_size')
        if isinstance(大小,str) and 大小.endswith('+'):
            return 托管过大('合并请求 '+str(引用['number'])+' 改动的文件多于 GitLab 列出的数量')
        读=自身.接口.rest(引用['repository']['host'],网址工具.合并请求路径(引用)+'/versions/'+str(版本['id'])+'?unidiff=true',信号)
        if not 读['ok']:
            return 读['failure']
        体=读['body']
        if not isinstance(体,dict) or not isinstance(体.get('diffs'),list):
            return 托管不可用('GitLab 对差异版本的响应不符合预期')
        return 差异工具.组装(体['diffs'],版本['base_commit_sha'],版本['head_commit_sha'],读文本)

    def 文件文本(自身,引用:dict,提交:object,路径:str,信号:object=None)->str|托管失败:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 失败
        if not 差异工具.是提交(提交):
            raise RuntimeError('forge-gitlab：提交无效 '+json.dumps(提交,ensure_ascii=False))
        return 差异工具.文件文本(自身.接口,引用,提交,路径,信号)

    def 文件网址(自身,引用:dict,提交:str,路径:str)->str:
        仓库=引用['repository']
        return 'https://'+仓库['host']+'/'+仓库['owner']+'/'+仓库['name']+'/-/blob/'+提交+'/'+'/'.join(quote(段,safe='') for 段 in 路径.split('/'))

    def 提交列表(自身,引用:dict,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 托管失败工具.对外(失败)
        上限=自身.限额.最大提交数
        页大小=100
        意外=托管不可用('GitLab 对提交列表的响应不符合预期')
        宿主=引用['repository']['host']
        路径=网址工具.合并请求路径(引用)+'/commits?per_page='+str(页大小)
        第一=自身.接口.rest页(宿主,路径+'&page=1',信号)
        if not 第一['ok']:
            return 托管失败工具.对外(第一['failure'])
        if not isinstance(第一['body'],list):
            return 托管失败工具.对外(意外)
        if len(第一['body'])==0:
            return 托管失败工具.对外(托管不可用('merge request '+str(引用['number'])+' lists no commits'))
        最新=第一['body'][0]
        if not isinstance(最新,dict) or not isinstance(最新.get('id'),str):
            return 托管失败工具.对外(意外)
        总数=第一.get('total')
        if 总数 is None:
            总数=len(第一['body'])
        跳过=max(0,总数-上限)
        页表={1:第一['body']}
        页号=跳过//页大小+1
        while (页号-1)*页大小<总数:
            if 页号 not in 页表:
                下一=自身.接口.rest页(宿主,路径+'&page='+str(页号),信号)
                if not 下一['ok']:
                    return 托管失败工具.对外(下一['failure'])
                if not isinstance(下一['body'],list):
                    return 托管失败工具.对外(意外)
                页表[页号]=下一['body']
            页号+=1
        有序=[]
        for 页 in sorted(页表):
            for 序号,条目 in enumerate(页表[页]):
                有序.append({'entry':条目,'position':(页-1)*页大小+序号})
        提交表=[]
        for 项 in 有序:
            if 项['position']<跳过:
                continue
            条目=项['entry']
            if not isinstance(条目,dict):
                return 托管失败工具.对外(意外)
            父表=条目.get('parent_ids') or []
            提交表.append({
                'sha':条目['id'],
                'parent':父表[0] if 父表 else None,
                'title':条目.get('title') or '',
                'author':条目.get('author_name'),
                'authoredAt':条目.get('authored_date'),
            })
        提交表.reverse()
        return 托管失败工具.对外({'headSha':最新['id'],'commits':提交表,'truncated':总数>上限})

    def 比较(自身,引用:dict,基址:str,头:str,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 托管失败工具.对外(失败)
        if not 差异工具.是提交(基址) or not 差异工具.是提交(头):
            raise RuntimeError('forge-gitlab：提交范围无效 '+json.dumps(基址+'..'+头,ensure_ascii=False))
        def 读文本(提交:str,路径:str)->str|托管失败:
            return 差异工具.文件文本(自身.接口,引用,提交,路径,信号)
        项目=quote(网址工具.核对项目(引用),safe='')
        读=自身.接口.rest(
            引用['repository']['host'],
            'projects/'+项目+'/repository/compare?from='+基址+'&to='+头+'&unidiff=true',
            信号,
        )
        if not 读['ok']:
            return 托管失败工具.对外(读['failure'])
        体=读['body']
        if not isinstance(体,dict) or not isinstance(体.get('diffs'),list):
            return 托管失败工具.对外(托管不可用('GitLab 对比较结果的响应不符合预期'))
        if 体.get('compare_timeout') is True:
            return 托管失败工具.对外(托管过大('GitLab stopped comparing '+基址+' with '+头))
        return 托管失败工具.对外(差异工具.组装(体['diffs'],基址,头,读文本))

    def 合并基址(自身,引用:dict,基址:str,头:str,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 托管失败工具.对外(失败)
        if not 差异工具.是提交(基址) or not 差异工具.是提交(头):
            raise RuntimeError('forge-gitlab：提交范围无效 '+json.dumps(基址+'..'+头,ensure_ascii=False))
        项目=quote(网址工具.核对项目(引用),safe='')
        读=自身.接口.rest(
            引用['repository']['host'],
            'projects/'+项目+'/repository/merge_base?refs[]='+基址+'&refs[]='+头,
            信号,
        )
        if not 读['ok']:
            return 托管失败工具.对外(读['failure'])
        体=读['body']
        if isinstance(体,dict) and 差异工具.是提交(体.get('id')):
            return 托管失败工具.对外(体['id'])
        return 托管失败工具.对外(托管不可用('GitLab 没有给出完整的合并基提交'))

    def 读评审(自身,引用:dict,头提交:str,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 托管失败工具.对外(失败)
        return 托管失败工具.对外(评审工具.读取评审线程(
            自身.接口,引用,头提交,自身.限额,
            lambda 文件:自身.位置补丁(引用,文件,信号),信号,
        ))

    def 状态(自身,引用表:list,作业数:int,信号:object=None,全部作业:bool=False)->dict:
        结果={}
        宿主=引用表[0]['repository']['host']
        变量={'jobs':作业数}
        for 序号,引用 in enumerate(引用表):
            变量['p'+str(序号)]=网址工具.核对项目(引用)
            变量['i'+str(序号)]=str(引用['number'])
        声明=['$jobs: Int!']+[f'$p{序号}: ID!, $i{序号}: String!' for 序号 in range(len(引用表))]
        选=['m'+str(序号)+': project(fullPath: $p'+str(序号)+') { mergeRequestsFfOnlyEnabled mergeRequest(iid: $i'+str(序号)+') { ...MergeRequestStatus } }' for 序号 in range(len(引用表))]
        读=自身.接口.graphql(宿主,'query('+', '.join(声明)+') {\n  '+'\n  '.join(选)+'\n}\n'+合并请求片段,变量,信号)
        if not 读['ok']:
            if isinstance(读['failure'],托管过大) and len(引用表)>1:
                半= (len(引用表)+1)//2
                for 部分 in (引用表[:半],引用表[半:]):
                    结果.update(自身.状态(部分,作业数,信号,全部作业))
                return 结果
            for 引用 in 引用表:
                结果[变更请求键工具.变更请求键(引用)]=读['failure']
            return 结果
        数据=读['body']
        for 序号,引用 in enumerate(引用表):
            键=变更请求键工具.变更请求键(引用)
            项目=数据.get('m'+str(序号)) if isinstance(数据,dict) else None
            if not isinstance(项目,dict):
                结果[键]=托管不可用('GitLab 对状态读取的响应不符合预期')
                continue
            节点=项目.get('mergeRequest')
            if 节点 is None:
                结果[键]=托管找不到('找不到合并请求 '+str(引用['number']))
                continue
            结果[键]=自身.快照(引用,bool(项目.get('mergeRequestsFfOnlyEnabled')),节点,全部作业,信号)
        return 结果

    def 快照(自身,引用:dict,仅快进:bool,节点:dict,全部作业:bool,信号:object)->dict|托管失败:
        '把一次状态读收成快照；作业翻页时头提交变了就停'
        #先收下首页作业，再按游标翻
        作业=list((((节点.get('headPipeline') or {}).get('jobs') or {}).get('nodes')) or [])
        页=((节点.get('headPipeline') or {}).get('jobs') or {}).get('pageInfo')
        字节=len(json.dumps(节点,ensure_ascii=False).encode('utf-8'))
        while 全部作业 and isinstance(页,dict) and 页.get('hasNextPage'):
            游标=页.get('endCursor')
            if 游标 is None:
                return 托管不可用('GitLab 作业分页没有前进')
            读=自身.接口.graphql(
                引用['repository']['host'],作业查询,
                {'path':网址工具.核对项目(引用),'iid':str(引用['number']),'cursor':游标},信号,
            )
            if not 读['ok']:
                return 读['failure']
            字节+=len(json.dumps(读['body'],ensure_ascii=False).encode('utf-8'))
            if 字节>自身.限额.最大输出字节:
                return 托管过大('合并请求 '+str(引用['number'])+' 的检查结果超过了 maxOutputBytes')
            下一=((读['body'] or {}).get('project') or {}).get('mergeRequest') if isinstance(读['body'],dict) else None
            下一作业=None if not isinstance(下一,dict) else ((下一.get('headPipeline') or {}).get('jobs'))
            if not isinstance(下一作业,dict):
                return 托管不可用('GitLab 对作业读取的响应不符合预期')
            下一头=((下一.get('diffRefs') or {}).get('headSha'))
            当前头=((节点.get('diffRefs') or {}).get('headSha'))
            if 下一头!=当前头:
                return 托管不可用('读取检查结果时合并请求的 head 已移动')
            作业.extend(下一作业.get('nodes') or [])
            页=下一作业.get('pageInfo')
        #需要合并检查时打一次 REST，并带上会关闭的议题
        if 状态工具.需要合并检查(节点):
            自身.接口.rest(引用['repository']['host'],网址工具.合并请求路径(引用),信号)
        关闭=自身.关闭议题(引用,节点.get('updatedAt'),信号)
        部件={
            'ref':引用,
            'fastForwardOnly':仅快进,
            'node':节点,
            'jobs':作业,
            'jobsTruncated':bool(页 and 页.get('hasNextPage')),
            'closingIssues':关闭['issues'],
            'closingIssuesTruncated':关闭['truncated'],
        }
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
        合并状态=节点.get('detailedMergeStatus') or 'UNCHECKED'
        未决定=frozenset(('UNCHECKED','CHECKING','PREPARING','APPROVALS_SYNCING'))
        未定=合并状态 in 未决定 or 状态工具.需要合并检查(节点) or 节点.get('mergeStatusEnum')=='CHECKING'
        if 未定:
            可合并='unknown'
        elif 节点.get('conflicts') or 合并状态=='CONFLICT':
            可合并='conflicting'
        else:
            可合并='mergeable'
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
        仅快进=部件['fastForwardOnly']
        基础='rebase' if 仅快进 else 'merge'
        if 节点.get('squashReadOnly'):
            合并方式=['squash' if 节点.get('squashOnMerge') else 基础]
        elif 节点.get('squash'):
            合并方式=['squash',基础]
        else:
            合并方式=[基础,'squash']
        for 评审人 in (节点.get('reviewers') or {}).get('nodes') or []:
            交互=评审人.get('mergeRequestInteraction') or {}
            if 交互.get('reviewState')=='REQUESTED_CHANGES':
                评审结论='changes-requested'
                break
        else:
            if 节点.get('approved'):
                评审结论='approved'
            elif 合并状态=='NOT_APPROVED':
                评审结论='review-required'
            else:
                评审结论='none'
        作者=None
        if 节点.get('author') is not None:
            作者=节点['author']['username'].lower()
        评审人结果=[]
        见过=set()
        等待中=frozenset(('UNREVIEWED','REVIEW_STARTED'))
        def 加入(登录:str,条目:dict):
            键=登录.lower()
            if 键==作者 or 键 in 见过:
                return
            见过.add(键)
            评审人结果.append(条目)
        for 评审人 in (节点.get('reviewers') or {}).get('nodes') or []:
            评审状态=((评审人.get('mergeRequestInteraction') or {}).get('reviewState')) or 'UNREVIEWED'
            if 评审状态=='APPROVED':
                结论词='approved'
            elif 评审状态=='REQUESTED_CHANGES':
                结论词='changes-requested'
            elif 评审状态=='REVIEWED':
                结论词='commented'
            elif 评审状态=='UNAPPROVED':
                结论词='dismissed'
            else:
                结论词=None
            加入(评审人['username'],{
                'kind':'bot' if 评审人.get('bot') else 'user',
                'login':评审人['username'],
                'avatarUrl':网址工具.头像网址(宿主,评审人.get('avatarUrl')),
                'requested':评审状态 in 等待中,
                'codeOwner':False,
                'verdict':结论词,
                'reviewedSha':None,
            })
        for 批准人 in (节点.get('approvedBy') or {}).get('nodes') or []:
            加入(批准人['username'],{
                'kind':'bot' if 批准人.get('bot') else 'user',
                'login':批准人['username'],
                'avatarUrl':网址工具.头像网址(宿主,批准人.get('avatarUrl')),
                'requested':False,
                'codeOwner':False,
                'verdict':'approved',
                'reviewedSha':None,
            })
        检查表=[]
        for 作业项 in 部件['jobs']:
            作业状态值=作业项.get('status')
            if 作业状态值=='SUCCESS':
                检查状态='success'
            elif 作业状态值=='FAILED':
                检查状态='neutral' if 作业项.get('allowFailure') else 'failure'
            elif 作业状态值 in ('CANCELED','CANCELING'):
                检查状态='cancelled'
            elif 作业状态值=='SKIPPED':
                检查状态='skipped'
            elif 作业状态值=='MANUAL':
                检查状态='skipped' if 作业项.get('allowFailure') else 'pending'
            else:
                检查状态='pending'
            路径=作业项.get('webPath')
            阶段=作业项.get('stage')
            检查表.append({
                'name':作业项['name'],
                'state':检查状态,
                'url':None if 路径 is None else 'https://'+宿主+路径,
                'workflow':None if 阶段 is None else 阶段.get('name'),
                'startedAt':作业项.get('startedAt'),
                'completedAt':作业项.get('finishedAt'),
                'rerun':重跑,
            })
        流水线状态=None if 流水线 is None else 流水线.get('status')
        if 流水线状态 is None:
            检查总览='none'
        elif 流水线状态 in ('SUCCESS','SKIPPED'):
            检查总览='success'
        elif 流水线状态 in ('FAILED','CANCELED'):
            检查总览='failure'
        else:
            检查总览='pending'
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
            'mergeMethods':合并方式,
            'branchUpdates':['rebase'] if 可变基 else [],
            'reviewDecision':评审结论,
            'reviewers':评审人结果,
            'reviewersTruncated':bool(评审人页.get('hasNextPage')) or bool(批准页.get('hasNextPage')),
            'canRequestReviews':打开 and 权限.get('updateMergeRequest'),
            'checks':检查表,
            'checksRollup':检查总览,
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

    def 关闭议题(自身,引用:dict,更新时刻:object,信号:object)->dict:
        键=变更请求键工具.变更请求键(引用)
        保留=自身.关闭缓存.get(键)
        if 保留 is not None and 保留['updatedAt']==更新时刻:
            return 保留
        读=自身.接口.rest(
            引用['repository']['host'],
            网址工具.合并请求路径(引用)+'/closes_issues?per_page='+str(关闭议题上限+1),信号,
        )
        if 读['ok']:
            体=读['body']
            if not isinstance(体,list):
                列表=None
            else:
                议题=[]
                列表坏=False
                for 项 in 体:
                    if not isinstance(项,dict):
                        列表坏=True
                        break
                    if not isinstance(项.get('iid'),int) or not isinstance(项.get('title'),str) or not isinstance(项.get('web_url'),str):
                        列表坏=True
                        break
                    匹配=re.fullmatch(r'https?://([^/]+)/(.+?)/-/(?:issues|work_items)/([0-9]+)(?:[/?#].*)?',项['web_url'].strip(),re.I)
                    if 匹配 is None:
                        位置=None
                    else:
                        位置=网址工具.定位(匹配.group(1),匹配.group(2).split('/'))
                        if 位置 is not None:
                            位置=dict(位置)
                            位置['number']=int(匹配.group(3))
                    if 位置 is None:
                        continue
                    议题.append({
                        'repository':{'forge':'gitlab','host':位置['host'],'owner':位置['owner'],'name':位置['name']},
                        'number':项['iid'],
                        'title':项['title'],
                        'state':'closed' if 项.get('state')=='closed' else 'open',
                        'url':项['web_url'],
                    })
                if 列表坏:
                    列表=None
                else:
                    列表={'issues':议题[:关闭议题上限],'truncated':len(议题)>关闭议题上限}
        else:
            列表=None
        if 列表 is None:
            return {'updatedAt':更新时刻,'issues':[] if 保留 is None else 保留['issues'],'truncated':True}
        条目={'updatedAt':更新时刻,'issues':列表['issues'],'truncated':列表['truncated']}
        自身.关闭缓存[键]=条目
        return 条目

    def 位置补丁(自身,引用:dict,文件:dict,信号:object)->str|None:
        if 文件.get('version') is not None:
            文件表=自身.版本文件(引用,文件['version'],信号)
            if 文件表 is not None:
                项=文件表.get(文件['newPath']) or 文件表.get(文件['oldPath'])
                if 项 is not None and 项.get('diff'):
                    return 项['diff']
        键=变更请求键工具.变更请求键(引用)+':'+文件['baseSha']+'..'+文件['headSha']+':'+文件['newPath']
        def 填充()->dict|None:
            def 文本(提交:str,路径:str)->str|None:
                读=差异工具.文件文本(自身.接口,引用,提交,路径,信号)
                if isinstance(读,str):
                    return 读
                if isinstance(读,托管找不到):
                    return ''
                return None
            之前=文本(文件['baseSha'],文件['oldPath'])
            之后=文本(文件['headSha'],文件['newPath'])
            if 之前 is None or 之后 is None:
                return None
            差异=差异工具.文本补丁('a/'+文件['oldPath'],'b/'+文件['newPath'],之前,之后)
            return {文件['newPath']:{'oldPath':文件['oldPath'],'newPath':文件['newPath'],'diff':差异}}
        文件表=自身.缓存(键,填充)
        if 文件表 is None:
            return None
        项=文件表.get(文件['newPath'])
        return None if 项 is None else 项.get('diff')

    def 版本文件(自身,引用:dict,版本号:object,信号:object)->dict|None:
        def 填充()->dict|None:
            def 读文本(提交:str,路径:str)->str|托管失败:
                return 差异工具.文件文本(自身.接口,引用,提交,路径,信号)
            读=自身.接口.rest(引用['repository']['host'],网址工具.合并请求路径(引用)+'/versions/'+str(版本号)+'?unidiff=true',信号)
            if not 读['ok'] or not isinstance(读.get('body'),dict):
                文件=None
            else:
                体=读['body']
                差异表=体.get('diffs')
                基址=体.get('base_commit_sha')
                头=体.get('head_commit_sha')
                if not isinstance(差异表,list) or not isinstance(基址,str) or not isinstance(头,str):
                    文件=None
                else:
                    文件=[]
                    for 项 in 差异表:
                        if not isinstance(项,dict):
                            文件=None
                            break
                        差异=差异工具.文件差异体(项,基址,头,读文本)
                        if not isinstance(差异,str):
                            文件=None
                            break
                        文件.append({'oldPath':项['old_path'],'newPath':项['new_path'],'diff':差异})
            if 文件 is None:
                return None
            结果={}
            for 项 in 文件:
                结果[项['oldPath']]=项
                结果[项['newPath']]=项
            return 结果
        return 自身.缓存(变更请求键工具.变更请求键(引用)+'@'+str(版本号),填充)

    def 文件表(自身,引用:dict,信号:object)->可调用:
        def 读版本(版本号:object)->dict|None:
            return 自身.版本文件(引用,版本号,信号)
        return 读版本

    def 缓存(自身,键:str,读取:可调用)->dict|None:
        '按键缓存版本差异；命中挪到最近，超字节就丢最旧的'
        #命中就把这项挪到队尾
        with 自身.锁:
            保留=自身.版本缓存.get(键)
            if 保留 is not None:
                del 自身.版本缓存[键]
                自身.版本缓存[键]=保留
                return 保留['files']
            在途=自身.填充中.get(键)
        #别人正在填这一键，等完再读
        if 在途 is not None:
            在途.wait()
            with 自身.锁:
                保留=自身.版本缓存.get(键)
            return None if 保留 is None else 保留['files']
        #自己填；放得下就入缓存，超了从最旧的丢
        事件=threading.Event()
        with 自身.锁:
            自身.填充中[键]=事件
        try:
            文件=读取()
            if 文件 is None:
                return None
            唯文件=list({id(项):项 for 项 in 文件.values()}.values())
            字节=sum(len((项.get('diff') or '').encode('utf-8')) for 项 in 唯文件)
            if 字节>自身.限额.最大缓存版本字节:
                return 文件
            with 自身.锁:
                自身.版本字节+=字节
                自身.版本缓存[键]={'bytes':字节,'files':文件}
                while 自身.版本字节>自身.限额.最大缓存版本字节 and 自身.版本缓存:
                    最旧=next(iter(自身.版本缓存))
                    旧=自身.版本缓存.pop(最旧)
                    自身.版本字节-=旧['bytes']
            return 文件
        finally:
            with 自身.锁:
                自身.填充中.pop(键,None)
            事件.set()
