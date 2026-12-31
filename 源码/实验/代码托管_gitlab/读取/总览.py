'流水线重试、请评审、候选评审人与变基'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from urllib.parse import quote
lazy from ...代码托管 import (
    托管失败,托管要登录,托管已变,托管找不到,托管不可用,托管被拒,托管失败工具,
)
lazy from ..支撑.网址 import 网址工具
if 仅类型检查:
    from ..提供方与接口.接口 import gitlab接口

__all__=['总览工具','评审人查询','设置评审人变更','再请评审变更','候选人查询']

候选上限=20
评审人上限=100
流水线规则=re.compile(r'^gid://gitlab/Ci::Pipeline/([1-9]\d{0,17})$')

评审人查询=(
    'query($path: ID!, $iid: String!) {\n'
    '  project(fullPath: $path) { mergeRequest(iid: $iid) { allowsMultipleReviewers reviewers(first: '
    +str(评审人上限)+') { nodes { id username } } } }\n'
    '}'
)
设置评审人变更=(
    'mutation($path: ID!, $iid: String!, $usernames: [String!]!) {\n'
    '  mergeRequestSetReviewers(input: { projectPath: $path, iid: $iid, reviewerUsernames: $usernames, operationMode: APPEND }) { errors }\n'
    '}'
)
再请评审变更=(
    'mutation($path: ID!, $iid: String!, $user: UserID!) {\n'
    '  mergeRequestReviewerRereview(input: { projectPath: $path, iid: $iid, userId: $user }) { errors }\n'
    '}'
)
候选人查询=(
    'query($path: ID!, $iid: String!, $search: String!) {\n'
    '  project(fullPath: $path) { autocompleteUsers(search: $search) { username name avatarUrl } mergeRequest(iid: $iid) { author { username } } }\n'
    '}'
)


class 总览工具:
    '流水线重试、请评审、候选评审人与变基'

    @staticmethod
    def 重跑检查(接口:gitlab接口,读取:可调用,引用:dict,请求:dict,信号:object=None)->dict|None:
        '头流水线失败且无在跑作业时重试'
        #头已经变了就是 stale；收集失败且没有在跑的流水线
        快照=读取()
        if isinstance(快照,托管失败):
            if isinstance(快照,托管要登录):
                return 托管失败工具.成失败字典(快照)
            return 托管失败工具.成失败字典(托管被拒(快照.消息))
        if 快照['headSha'].lower()!=请求['headSha'].lower():
            return 托管失败工具.成失败字典(托管已变('合并请求的 head 已从 '+请求['headSha']+' 变为 '+快照['headSha']))
        失败=set()
        在跑=set()
        for 检查 in 快照.get('checks') or []:
            重跑=检查.get('rerun')
            if not isinstance(重跑,str):
                continue
            匹配=流水线规则.match(重跑)
            if 匹配 is None:
                continue
            流水线=匹配.group(1)
            if 检查.get('state')=='failure':
                失败.add(流水线)
            elif 检查.get('state')=='pending':
                在跑.add(流水线)
        待重试=[项 for 项 in 失败 if 项 not in 在跑]
        #没有可重试的就失败；有的逐条 POST retry
        if len(待重试)==0:
            if len(失败)==0:
                消息='head 流水线里没有可以重试的失败 GitLab 作业'
            else:
                消息='head 流水线仍在跑作业；等失败作业结束后再重试'
            return 托管失败工具.成失败字典(托管被拒(消息))
        项目=quote(网址工具.核对项目(引用),safe='')
        for 流水线 in 待重试:
            写出=接口.写入(引用['repository']['host'],['-X','POST','projects/'+项目+'/pipelines/'+流水线+'/retry'],信号)
            if not 写出['ok']:
                return 托管失败工具.成失败字典(写出['failure'])
        return None

    @staticmethod
    def 请求评审(接口:gitlab接口,引用:dict,请求:dict,信号:object=None)->dict|None:
        '追加评审人；已有的再请一次'
        #先读当前评审人；读不懂就失败
        评审表=请求.get('reviewers') or []
        if len(评审表)==0:
            return 托管失败工具.成失败字典(托管被拒('没有指定评审人'))
        if any(项.get('kind')=='team' for 项 in 评审表):
            return 托管失败工具.成失败字典(托管被拒('GitLab 没有团队评审人'))
        宿主=引用['repository']['host']
        变量={'path':网址工具.核对项目(引用),'iid':str(引用['number'])}
        读=接口.graphql(宿主,评审人查询,变量,信号)
        if not 读['ok']:
            if isinstance(读['failure'],托管要登录):
                return 托管失败工具.成失败字典(读['failure'])
            return 托管失败工具.成失败字典(托管被拒(读['failure'].消息))
        项目=(读['body'] or {}).get('project') if isinstance(读['body'],dict) else None
        合并=None if not isinstance(项目,dict) else 项目.get('mergeRequest')
        if not isinstance(合并,dict):
            return 托管失败工具.成失败字典(托管被拒('GitLab 对评审人读取的响应不符合预期'))
        当前={}
        for 节点 in ((合并.get('reviewers') or {}).get('nodes') or []):
            if isinstance(节点,dict) and isinstance(节点.get('username'),str):
                当前[节点['username'].lower()]=节点['id']
        #已在名单上的再请，不在的追加；不允许多人时拒绝
        再请=[]
        新增=[]
        for 项 in 评审表:
            键=项['login'].lower()
            if 键 in 当前:
                标识=当前[键]
                if 标识 not in 再请:
                    再请.append(标识)
            elif not any(已.lower()==键 for 已 in 新增):
                新增.append(项['login'])
        if not 合并.get('allowsMultipleReviewers') and len(当前)+len(新增)>1:
            return 托管失败工具.成失败字典(托管被拒('这个 GitLab 合并请求只接受一位评审人；请在 GitLab 上更换评审人'))
        if 新增:
            设置=接口.变更(宿主,设置评审人变更,{**变量,'usernames':新增},'mergeRequestSetReviewers',信号)
            if isinstance(设置,托管失败):
                return 托管失败工具.成失败字典(设置)
        for 用户 in 再请:
            再=接口.变更(宿主,再请评审变更,{**变量,'user':用户},'mergeRequestReviewerRereview',信号)
            if isinstance(再,托管失败):
                return 托管失败工具.成失败字典(再)
        return None

    @staticmethod
    def 评审候选人(接口:gitlab接口,引用:dict,查询:str,信号:object=None)->list|dict:
        '可请评审的账号，最多 20，不含作者'
        宿主=引用['repository']['host']
        变量={'path':网址工具.核对项目(引用),'iid':str(引用['number']),'search':查询.strip()}
        读=接口.graphql(宿主,候选人查询,变量,信号)
        if not 读['ok']:
            return 托管失败工具.成失败字典(读['failure'])
        项目=(读['body'] or {}).get('project') if isinstance(读['body'],dict) else None
        if 项目 is None and isinstance(读['body'],dict) and 'project' not in 读['body']:
            return 托管失败工具.成失败字典(托管不可用('GitLab 对评审人列表的响应不符合预期'))
        if 项目 is None:
            return 托管失败工具.成失败字典(托管找不到('project '+网址工具.核对项目(引用)+' is not visible'))
        作者=None
        合并=项目.get('mergeRequest') if isinstance(项目,dict) else None
        if isinstance(合并,dict) and isinstance(合并.get('author'),dict):
            作者=合并['author']['username'].lower()
        #作者不进候选人，凑满上限就停
        结果=[]
        for 用户 in 项目.get('autocompleteUsers') or []:
            if not isinstance(用户,dict):
                continue
            if 用户['username'].lower()==作者:
                continue
            结果.append({
                'login':用户['username'],
                'name':用户.get('name') or '',
                'suggested':False,
                'avatarUrl':网址工具.头像网址(宿主,用户.get('avatarUrl')),
            })
            if len(结果)>=候选上限:
                break
        return 结果

    @staticmethod
    def 更新分支(接口:gitlab接口,引用:dict,请求:dict,信号:object=None)->dict|None:
        '只支持 rebase；头变了返回 stale'
        if 请求.get('method')!='rebase':
            return 托管失败工具.成失败字典(托管被拒('GitLab 只能通过变基来更新合并请求的分支'))
        宿主=引用['repository']['host']
        读=接口.rest(宿主,网址工具.合并请求路径(引用)+'?include_rebase_in_progress=true',信号)
        if not 读['ok']:
            if isinstance(读['failure'],托管要登录):
                return 托管失败工具.成失败字典(读['failure'])
            return 托管失败工具.成失败字典(托管被拒(读['failure'].消息))
        体=读['body']
        if not isinstance(体,dict) or not isinstance(体.get('sha'),str):
            return 托管失败工具.成失败字典(托管被拒('GitLab 对合并请求读取的响应不符合预期'))
        if 体['sha'].lower()!=请求['headSha'].lower():
            return 托管失败工具.成失败字典(托管已变('合并请求的 head 已从 '+请求['headSha']+' 变为 '+体['sha']))
        if 体.get('rebase_in_progress') is True:
            return 托管失败工具.成失败字典(托管被拒('GitLab 已经在变基这个合并请求'))
        写出=接口.写入(宿主,['-X','PUT',网址工具.合并请求路径(引用)+'/rebase'],信号)
        return None if 写出['ok'] else 托管失败工具.成失败字典(写出['failure'])
