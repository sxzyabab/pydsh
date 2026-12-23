'合并请求差异版本与两次提交比较'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import re
from difflib import unified_diff
from urllib.parse import quote
from ...代码托管 import 托管失败,托管过大,托管已变,托管不可用
from ..支撑.网址 import 核对项目,合并请求路径
if 仅类型检查:
    from ..提供方与接口.接口 import gitlab接口

__all__=[
    '是提交','最新版本','版本补丁','比较补丁','版本文件差异',
    '文本补丁','合并基址','文件文本',
]

提交正则=re.compile(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$',re.I)

def 是提交(值:object)->bool:
    '完整 40 或 64 位十六进制提交名'
    return isinstance(值,str) and 提交正则.fullmatch(值) is not None

def 最新版本(接口:gitlab接口,引用:dict,头提交:str,信号:object=None)->dict|托管失败:
    '最新差异版本且头等于期望提交；否则 stale 或失败'
    读=接口.rest(引用['repository']['host'],合并请求路径(引用)+'/versions?per_page=1',信号)
    if not 读['ok']:
        return 读['failure']
    if not isinstance(读['body'],list) or len(读['body'])==0:
        return 托管已变('合并请求 '+str(引用['number'])+' 还没有差异版本')
    最新=读['body'][0]
    if not isinstance(最新,dict) or not isinstance(最新.get('id'),int):
        return 托管不可用('GitLab 对差异版本列表的响应不符合预期')
    头=最新.get('head_commit_sha')
    if not isinstance(头,str):
        return 托管不可用('GitLab 对差异版本列表的响应不符合预期')
    if 头.lower()!=头提交.lower():
        return 托管已变('合并请求的 head 已从 '+头提交+' 变为 '+头)
    return 最新

def 文本补丁(旧名:str,新名:str,之前:str,之后:str)->str:
    '两边文本收成带 ---/+++/hunk 的统一差异'
    行表=list(unified_diff(
        之前.splitlines(keepends=True),
        之后.splitlines(keepends=True),
        fromfile=旧名,tofile=新名,n=3,
    ))
    if len(行表)==0:
        return '--- '+旧名+'\n+++ '+新名+'\n'
    return ''.join(行表)

def 比较文本(文件:dict,基址:str,头:str,读文本:可调用)->str|托管失败:
    '折叠或过大的空差异用两端文本再比'
    之前='' if 文件.get('new_file') else 读文本(基址,文件['old_path'])
    if not isinstance(之前,str):
        return 之前
    之后='' if 文件.get('deleted_file') else 读文本(头,文件['new_path'])
    if not isinstance(之后,str):
        return 之后
    旧名='/dev/null' if 文件.get('new_file') else 'a/'+文件['old_path']
    新名='/dev/null' if 文件.get('deleted_file') else 'b/'+文件['new_path']
    if '\0' in 之前 or '\0' in 之后:
        return 'Binary files '+旧名+' and '+新名+' differ\n'
    return 文本补丁(旧名,新名,之前,之后)

def 文件差异体(文件:dict,基址:str,头:str,读文本:可调用)->str|托管失败:
    'GitLab 给出的差异，或折叠时再比文本'
    差异=文件.get('diff') or ''
    if 差异=='' and (文件.get('collapsed') or 文件.get('too_large')):
        return 比较文本(文件,基址,头,读文本)
    return 差异

def 组装(文件表:list,基址:str,头:str,读文本:可调用)->str|托管失败:
    '按路径排序拼成一份统一补丁'
    有序=sorted(文件表,key=lambda 项:(项.get('old_path') or '')+'\0'+(项.get('new_path') or ''))
    部分=[]
    for 文件 in 有序:
        头行=['diff --git a/'+文件['old_path']+' b/'+文件['new_path']]
        if 文件.get('new_file'):
            头行.append('new file mode '+(文件.get('b_mode') or '100644'))
        elif 文件.get('deleted_file'):
            头行.append('deleted file mode '+(文件.get('a_mode') or '100644'))
        elif 文件.get('a_mode') and 文件.get('b_mode') and 文件['a_mode']!=文件['b_mode']:
            头行.append('old mode '+文件['a_mode'])
            头行.append('new mode '+文件['b_mode'])
        if 文件.get('renamed_file'):
            头行.append('rename from '+文件['old_path'])
            头行.append('rename to '+文件['new_path'])
        体=文件差异体(文件,基址,头,读文本)
        if not isinstance(体,str):
            return 体
        if 体!='' and not 体.endswith('\n'):
            体=体+'\n'
        部分.append('\n'.join(头行)+'\n'+体)
    return ''.join(部分)

def 版本补丁(接口:gitlab接口,引用:dict,版本:dict,读文本:可调用,信号:object=None)->str|托管失败:
    '读一个差异版本的统一补丁'
    大小=版本.get('real_size')
    if isinstance(大小,str) and 大小.endswith('+'):
        return 托管过大('合并请求 '+str(引用['number'])+' 改动的文件多于 GitLab 列出的数量')
    读=接口.rest(引用['repository']['host'],合并请求路径(引用)+'/versions/'+str(版本['id'])+'?unidiff=true',信号)
    if not 读['ok']:
        return 读['failure']
    体=读['body']
    if not isinstance(体,dict) or not isinstance(体.get('diffs'),list):
        return 托管不可用('GitLab 对差异版本的响应不符合预期')
    return 组装(体['diffs'],版本['base_commit_sha'],版本['head_commit_sha'],读文本)

def 比较补丁(接口:gitlab接口,引用:dict,基址:str,头:str,读文本:可调用,信号:object=None)->str|托管失败:
    '项目内两次提交的统一补丁'
    项目=quote(核对项目(引用),safe='')
    读=接口.rest(
        引用['repository']['host'],
        'projects/'+项目+'/repository/compare?from='+基址+'&to='+头+'&unidiff=true',
        信号,
    )
    if not 读['ok']:
        return 读['failure']
    体=读['body']
    if not isinstance(体,dict) or not isinstance(体.get('diffs'),list):
        return 托管不可用('GitLab 对比较结果的响应不符合预期')
    if 体.get('compare_timeout') is True:
        return 托管过大('GitLab stopped comparing '+基址+' with '+头)
    return 组装(体['diffs'],基址,头,读文本)

def 版本文件差异(接口:gitlab接口,引用:dict,版本号:object,读文本:可调用,信号:object=None)->list|None:
    '一个差异版本的逐文件差异；失败返回 None'
    读=接口.rest(引用['repository']['host'],合并请求路径(引用)+'/versions/'+str(版本号)+'?unidiff=true',信号)
    if not 读['ok'] or not isinstance(读.get('body'),dict):
        return None
    体=读['body']
    差异表=体.get('diffs')
    基址=体.get('base_commit_sha')
    头=体.get('head_commit_sha')
    if not isinstance(差异表,list) or not isinstance(基址,str) or not isinstance(头,str):
        return None
    文件=[]
    for 项 in 差异表:
        if not isinstance(项,dict):
            return None
        差异=文件差异体(项,基址,头,读文本)
        if not isinstance(差异,str):
            return None
        文件.append({'oldPath':项['old_path'],'newPath':项['new_path'],'diff':差异})
    return 文件

def 合并基址(接口:gitlab接口,引用:dict,基址:str,头:str,信号:object=None)->str|托管失败:
    '两次提交的合并基址'
    项目=quote(核对项目(引用),safe='')
    读=接口.rest(
        引用['repository']['host'],
        'projects/'+项目+'/repository/merge_base?refs[]='+基址+'&refs[]='+头,
        信号,
    )
    if not 读['ok']:
        return 读['failure']
    体=读['body']
    if isinstance(体,dict) and 是提交(体.get('id')):
        return 体['id']
    return 托管不可用('GitLab 没有给出完整的合并基提交')

def 文件文本(接口:gitlab接口,引用:dict,提交:str,路径:str,信号:object=None)->str|托管失败:
    '某次提交上的文件原文'
    项目=quote(核对项目(引用),safe='')
    return 接口.rest文本(
        引用['repository']['host'],
        'projects/'+项目+'/repository/files/'+quote(路径,safe='')+'/raw?ref='+提交,
        信号,
    )
