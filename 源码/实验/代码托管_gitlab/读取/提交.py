'合并请求提交列表，最老的在前'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...代码托管 import 托管失败,托管不可用
from ..支撑.网址 import 合并请求路径
if 仅类型检查:
    from ..提供方与接口.接口 import gitlab接口

__all__=['读取提交']

页大小=100

def 读取提交(接口:gitlab接口,引用:dict,上限:int,信号:object=None)->dict|托管失败:
    '最多上限条提交，最老在前；X-Total 决定翻页'
    #第一页决定总数；空列表或结构不对就失败
    意外=托管不可用('GitLab 对提交列表的响应不符合预期')
    宿主=引用['repository']['host']
    路径=合并请求路径(引用)+'/commits?per_page='+str(页大小)
    第一=接口.rest页(宿主,路径+'&page=1',信号)
    if not 第一['ok']:
        return 第一['failure']
    if not isinstance(第一['body'],list):
        return 意外
    if len(第一['body'])==0:
        return 托管不可用('merge request '+str(引用['number'])+' lists no commits')
    最新=第一['body'][0]
    if not isinstance(最新,dict) or not isinstance(最新.get('id'),str):
        return 意外
    总数=第一.get('total')
    if 总数 is None:
        总数=len(第一['body'])
    #按页补齐，再从跳过位置收成提交，最后把最老的放到前面
    跳过=max(0,总数-上限)
    页表={1:第一['body']}
    页号=跳过//页大小+1
    while (页号-1)*页大小<总数:
        if 页号 not in 页表:
            下一=接口.rest页(宿主,路径+'&page='+str(页号),信号)
            if not 下一['ok']:
                return 下一['failure']
            if not isinstance(下一['body'],list):
                return 意外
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
            return 意外
        父表=条目.get('parent_ids') or []
        提交表.append({
            'sha':条目['id'],
            'parent':父表[0] if 父表 else None,
            'title':条目.get('title') or '',
            'author':条目.get('author_name'),
            'authoredAt':条目.get('authored_date'),
        })
    提交表.reverse()
    return {'headSha':最新['id'],'commits':提交表,'truncated':总数>上限}
