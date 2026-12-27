'读合并请求讨论与草稿笔记，收成评审线程'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json,re
from datetime import datetime,timezone
from ...代码托管 import 托管失败,托管已变,托管不可用
from ..支撑.并发池 import 并发执行
from ..支撑.网址 import 头像网址,核对项目,合并请求路径
if 仅类型检查:
    from ..配置 import gitlab限额
    from ..提供方与接口.接口 import gitlab接口

__all__=['草稿评审标识','草稿评论标识','笔记标识','讨论标识','读取评审线程']

页大小=100
版本页=100
草稿评审标识='draft-notes'
草稿前缀='draft-'

权限查询=(
    'query($path: ID!, $iid: String!, $cursor: String) {\n'
    '  currentUser { username avatarUrl }\n'
    '  project(fullPath: $path) { mergeRequest(iid: $iid) {\n'
    '    userPermissions { createNote }\n'
    '    reviewers(first: '+str(页大小)+') { nodes { username } }\n'
    '    discussions(first: '+str(页大小)+', after: $cursor) {\n'
    '      pageInfo { hasNextPage endCursor }\n'
    '      nodes {\n'
    '        id resolvable userPermissions { resolveNote }\n'
    '        notes(first: '+str(页大小)+') { pageInfo { hasNextPage } nodes { id userPermissions { adminNote } } }\n'
    '      }\n'
    '    }\n'
    '  } }\n'
    '}'
)

def 草稿评论标识(编号:object)->str:
    '草稿笔记的评论 id'
    return 草稿前缀+str(编号)

def 草稿线程标识(编号:object)->str:
    '草稿开帖的线程 id'
    return 草稿前缀+str(编号)

def 笔记标识(标识:object)->dict|None:
    '解析评论 id；不认识则 None'
    if not isinstance(标识,str) or not re.fullmatch(r'(?:draft-)?[1-9]\d{0,17}',标识):
        return None
    草稿=标识.startswith(草稿前缀)
    return {'draft':草稿,'id':标识[len(草稿前缀):] if 草稿 else 标识}

def 讨论标识(标识:object)->str|None:
    '解析讨论 id；草稿线程或不认识则 None'
    if isinstance(标识,str) and re.fullmatch(r'[0-9a-f]{40}',标识):
        return 标识
    return None

def 字节内(线程表:list,上限:int)->tuple:
    '按 JSON 字节截断线程列表'
    保留=[]
    用量=2
    for 线程 in 线程表:
        块=len(json.dumps(线程,ensure_ascii=False).encode('utf-8'))
        if 用量+块>上限 and 保留:
            return 保留,True
        保留.append(线程)
        用量+=块+1
    return 保留,False

def 读讨论页(接口:gitlab接口,引用:dict,上限:int,信号:object)->dict|托管失败:
    '翻页读讨论，最多上限条可成线程的讨论'
    #系统笔记和没有位置的跳过，凑满上限或没有下一页就停
    宿主=引用['repository']['host']
    路径=合并请求路径(引用)+'/discussions?per_page='+str(页大小)
    讨论=[]
    截断=False
    页=1
    while True:
        读=接口.rest(宿主,路径+'&page='+str(页),信号)
        if not 读['ok']:
            return 读['failure']
        if not isinstance(读['body'],list):
            return 托管不可用('GitLab 对讨论读取的响应不符合预期')
        if len(读['body'])==0:
            break
        for 项 in 读['body']:
            if not isinstance(项,dict) or not isinstance(项.get('notes'),list) or len(项['notes'])==0:
                continue
            首=项['notes'][0]
            if not isinstance(首,dict) or not isinstance(首.get('position'),dict):
                continue
            if 首.get('system'):
                continue
            讨论.append(项)
            if len(讨论)>=上限:
                截断=True
                return {'discussions':讨论,'truncated':截断}
        if len(读['body'])<页大小:
            break
        页+=1
    return {'discussions':讨论,'truncated':截断}

def 读权限(接口:gitlab接口,引用:dict,信号:object)->dict|托管失败:
    '当前用户与讨论上的权限'
    #当前用户和合并请求；没有合并请求就只交查看者
    变量={'path':核对项目(引用),'iid':str(引用['number']),'cursor':None}
    读=接口.graphql(引用['repository']['host'],权限查询,变量,信号)
    if not 读['ok']:
        return 读['failure']
    体=读['body']
    if not isinstance(体,dict):
        return 托管不可用('GitLab 对讨论读取的响应不符合预期')
    用户=体.get('currentUser')
    合并=((体.get('project') or {}) if isinstance(体.get('project'),dict) else {}).get('mergeRequest')
    if not isinstance(合并,dict):
        return {
            'viewer':None if not isinstance(用户,dict) else {'username':用户['username'],'avatarUrl':用户.get('avatarUrl')},
            'reviewer':False,
            'comment':False,
            'resolve':set(),
            'admin':set(),
            'truncated':False,
        }
    #讨论上能解决的、笔记上能管的收进集合
    评审人={节点['username'].lower() for 节点 in ((合并.get('reviewers') or {}).get('nodes') or []) if isinstance(节点,dict)}
    查看者=None if not isinstance(用户,dict) else 用户['username'].lower()
    可解决=set()
    可管=set()
    for 节点 in ((合并.get('discussions') or {}).get('nodes') or []):
        if not isinstance(节点,dict):
            continue
        if (节点.get('userPermissions') or {}).get('resolveNote'):
            可解决.add(节点['id'])
        for 笔记 in ((节点.get('notes') or {}).get('nodes') or []):
            if isinstance(笔记,dict) and (笔记.get('userPermissions') or {}).get('adminNote'):
                可管.add(str(笔记['id']))
    return {
        'viewer':None if not isinstance(用户,dict) else {'username':用户['username'],'avatarUrl':用户.get('avatarUrl')},
        'reviewer':查看者 in 评审人 if 查看者 else False,
        'comment':bool((合并.get('userPermissions') or {}).get('createNote')),
        'resolve':可解决,
        'admin':可管,
        'truncated':bool(((合并.get('discussions') or {}).get('pageInfo') or {}).get('hasNextPage')),
    }

def 评论项(引用:dict,笔记:dict,可管:bool)->dict:
    '一条已发布笔记'
    作者=笔记.get('author')
    宿主=引用['repository']['host']
    return {
        'id':str(笔记['id']),
        'author':None if not isinstance(作者,dict) else {
            'login':作者['username'],
            'avatarUrl':头像网址(宿主,作者.get('avatar_url')),
            'bot':False,
        },
        'body':笔记.get('body') or '',
        'createdAt':笔记.get('created_at'),
        'pending':False,
        'url':'https://'+宿主+'/'+引用['repository']['owner']+'/'+引用['repository']['name']+'/-/merge_requests/'+str(引用['number'])+'#note_'+str(笔记['id']),
        'viewerCanEdit':可管,
        'viewerCanDelete':可管,
    }

def 放位(位置:dict,头提交:str,版本于:可调用,文件补丁:可调用)->dict:
    '当前位置与原始位置'
    #原始行位按 new_line 或 old_line；多行再看 line_range
    基=位置.get('base_sha')
    头=位置.get('head_sha')
    旧路=位置.get('old_path')
    新路=位置.get('new_path')
    当前=头 is not None and 头.lower()==头提交.lower()
    原始={
        'path':新路 or 旧路 or '',
        'side':'R' if 位置.get('new_line') is not None else 'L',
        'startLine':位置.get('new_line') or 位置.get('old_line') or 1,
        'endLine':位置.get('new_line') or 位置.get('old_line') or 1,
        'baseSha':基,
        'headSha':头,
    }
    范围=位置.get('line_range')
    if isinstance(范围,dict):
        起=范围.get('start') or {}
        终=范围.get('end') or {}
        if 原始['side']=='R':
            原始['startLine']=起.get('new_line') or 原始['startLine']
            原始['endLine']=终.get('new_line') or 原始['endLine']
        else:
            原始['startLine']=起.get('old_line') or 原始['startLine']
            原始['endLine']=终.get('old_line') or 原始['endLine']
    #头已经不是这次提交时，补一块当时的 hunk
    结果={'original':原始,'current':原始 if 当前 else None,'hunk':None}
    if not 当前 and 基 and 头 and 旧路 and 新路:
        版本号=版本于(头)
        补丁=文件补丁({'version':版本号,'baseSha':基,'headSha':头,'oldPath':旧路,'newPath':新路})
        结果['hunk']=补丁
    return 结果

def 读取评审线程(接口:gitlab接口,引用:dict,头提交:str,限额:gitlab限额,文件补丁:可调用,信号:object=None)->dict|托管失败:
    '读讨论、草稿、批准与权限，收成评审数据'
    #权限、讨论、草稿、批准和版本一起读；头变了就是 stale
    宿主=引用['repository']['host']
    权限=读权限(接口,引用,信号)
    if isinstance(权限,托管失败):
        return 权限
    讨论读=读讨论页(接口,引用,限额.最大评审线程,信号)
    if isinstance(讨论读,托管失败):
        return 讨论读
    草稿读=接口.rest(宿主,合并请求路径(引用)+'/draft_notes',信号)
    if not 草稿读['ok']:
        return 草稿读['failure']
    if not isinstance(草稿读['body'],list):
        return 托管不可用('GitLab 对草稿备注读取的响应不符合预期')
    批准读=接口.rest(宿主,合并请求路径(引用)+'/approvals',信号)
    已批准=False
    可批准=False
    if 批准读['ok'] and isinstance(批准读['body'],dict):
        已批准=bool(批准读['body'].get('user_has_approved'))
        可批准=bool(批准读['body'].get('user_can_approve'))
    版本读=接口.rest(宿主,合并请求路径(引用)+'/versions?per_page='+str(版本页),信号)
    if not 版本读['ok']:
        return 版本读['failure']
    if not isinstance(版本读['body'],list):
        return 托管不可用('GitLab 对讨论读取的响应不符合预期')
    最新=版本读['body'][0] if 版本读['body'] else None
    最新头=None if not isinstance(最新,dict) else 最新.get('head_commit_sha')
    if not isinstance(最新头,str) or 最新头.lower()!=头提交.lower():
        return 托管已变('合并请求的 head 已从 '+头提交+' 变为 '+(最新头 or '没有差异版本'))
    版本表={}
    for 版本 in 版本读['body']:
        if isinstance(版本,dict) and isinstance(版本.get('head_commit_sha'),str):
            版本表[版本['head_commit_sha'].lower()]=None if 版本.get('state')=='without_files' else 版本.get('id')
    #草稿拆成回复和开帖，再并进讨论
    def 版本于(头:str)->object:
        return 版本表.get(头.lower())
    查看者=权限['viewer']
    作者=None if 查看者 is None else {
        'login':查看者['username'],
        'avatarUrl':头像网址(宿主,查看者.get('avatarUrl')),
        'bot':False,
    }
    读时=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]+'Z'
    回复={}
    开帖=[]
    for 草稿 in 草稿读['body']:
        if not isinstance(草稿,dict):
            continue
        待发={
            'id':草稿评论标识(草稿['id']),
            'author':作者,
            'body':草稿.get('note') or '',
            'createdAt':读时,
            'pending':True,
            'url':None,
            'viewerCanEdit':True,
            'viewerCanDelete':True,
        }
        讨论号=草稿.get('discussion_id')
        位=草稿.get('position')
        if 讨论号 is not None:
            回复.setdefault(讨论号,[]).append(待发)
        elif isinstance(位,dict) and 位.get('head_sha') is not None:
            开帖.append({'draft':草稿,'position':位,'comment':待发})
    源表=[]
    for 讨论 in 讨论读['discussions']:
        首=讨论['notes'][0]
        源表.append({
            'position':首['position'],
            'rest':{
                'id':讨论['id'],
                'resolved':首.get('resolved') is True,
                'viewerCanReply':权限['comment'],
                'viewerCanResolve':讨论['id'] in 权限['resolve'],
                'comments':[
                    *[评论项(引用,笔记,str(笔记['id']) in 权限['admin']) for 笔记 in 讨论['notes'] if isinstance(笔记,dict) and not 笔记.get('system')],
                    *回复.get(讨论['id'],[]),
                ],
            },
        })
    for 项 in 开帖:
        源表.append({
            'position':项['position'],
            'rest':{
                'id':草稿线程标识(项['draft']['id']),
                'resolved':False,
                'viewerCanReply':False,
                'viewerCanResolve':False,
                'comments':[项['comment']],
            },
        })
    #按行位放好，超字节就截断
    放好=[None]*len(源表)
    def 放一项(序号:int):
        源=源表[序号]
        放好[序号]={**放位(源['position'],头提交,版本于,文件补丁),**源['rest']}
    并发执行(range(len(源表)),限额.最大并发请求,放一项)
    线程,字节截断=字节内(放好,限额.最大输出字节)
    return {
        'headSha':头提交,
        'threads':线程,
        'truncated':讨论读['truncated'] or 权限['truncated'] or 字节截断,
        'pendingReview':草稿评审标识 if 草稿读['body'] else None,
        'viewerCanComment':权限['comment'],
        'viewerCanApprove':可批准 or 已批准,
        'viewerHasApproved':已批准,
        'viewerCanRequestChanges':权限['reviewer'],
        'viewerCanReview':权限['comment'],
    }
