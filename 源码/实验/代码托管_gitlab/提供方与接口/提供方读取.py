'GitLab 提供方的读取角色：合并请求快照、差异、提交、文件与评审线程'
from __future__ import annotations
from collections.abc import Callable as 可调用
import json,threading
from urllib.parse import quote
from ...代码托管 import (
    变更请求键,托管失败,托管要登录,托管过大,托管找不到,托管不可用,对外,
)
from ..读取.提交 import 读取提交
from ..读取.差异 import (
    是提交,最新版本,版本补丁,比较补丁,版本文件差异,文本补丁,
    合并基址 as 读取合并基址,
    文件文本 as 读取文件文本,
)
from ..读取.状态 import 轮询作业数,作业页大小,作业查询,状态查询,需要合并检查,做成快照,关闭议题列表
from ..支撑.并发池 import 并发执行
from ..支撑.网址 import 核对项目,合并请求路径,编码路径,解析远端网址,解析合并请求网址,做成仓库
from ..写入与评审.评审 import 读取评审线程

__all__=['提供方读取']

关闭议题上限=25
头查找上限=20

class 提供方读取:
    'GitLab 提供方的读取角色，与 提供方写入 合成 gitlab提供方'
    def 从远端找仓库(自身,网址:str)->dict|None:
        位置=解析远端网址(网址)
        if 位置 is None or 位置['host'] not in 自身.已服务:
            return None
        return 做成仓库(位置)

    def 从网址找变更请求(自身,网址:str)->dict|None:
        解析=解析合并请求网址(网址)
        if 解析 is None or 解析['host'] not in 自身.已服务:
            return None
        return {'repository':做成仓库(解析),'number':解析['number']}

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
                结果[变更请求键(引用)]=失败
                continue
            按宿主.setdefault(引用['repository']['host'],[]).append(引用)
        for 一组 in 按宿主.values():
            大小=自身.限额.状态批大小
            for 起点 in range(0,len(一组),大小):
                块表.append(一组[起点:起点+大小])
        def 跑块(块:list):
            for 键,项 in 自身.状态(块,轮询作业数,信号).items():
                结果[键]=项
        并发执行(块表,自身.限额.最大并发请求,跑块)
        return 结果

    def 抓取检查(自身,引用:dict,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 失败
        return 自身.状态([引用],作业页大小,信号,True)[变更请求键(引用)]

    def 按头查找(自身,仓库:dict,分支:str,信号:object=None)->list:
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            raise RuntimeError(失败.消息)
        项目=quote(核对项目({'repository':仓库,'number':1}),safe='')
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
        if not 是提交(头提交):
            raise RuntimeError('forge-gitlab：head 提交无效 '+json.dumps(头提交,ensure_ascii=False))
        版本=最新版本(自身.接口,引用,头提交,信号)
        if isinstance(版本,托管失败):
            return 版本
        def 读文本(提交:str,路径:str)->str|托管失败:
            return 读取文件文本(自身.接口,引用,提交,路径,信号)
        return 版本补丁(自身.接口,引用,版本,读文本,信号)

    def 文件文本(自身,引用:dict,提交:object,路径:str,信号:object=None)->str|托管失败:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 失败
        if not 是提交(提交):
            raise RuntimeError('forge-gitlab：提交无效 '+json.dumps(提交,ensure_ascii=False))
        return 读取文件文本(自身.接口,引用,提交,路径,信号)

    def 文件网址(自身,引用:dict,提交:str,路径:str)->str:
        仓库=引用['repository']
        return 'https://'+仓库['host']+'/'+仓库['owner']+'/'+仓库['name']+'/-/blob/'+提交+'/'+编码路径(路径)

    def 提交列表(自身,引用:dict,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 对外(失败)
        return 对外(读取提交(自身.接口,引用,自身.限额.最大提交数,信号))

    def 比较(自身,引用:dict,基址:str,头:str,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 对外(失败)
        if not 是提交(基址) or not 是提交(头):
            raise RuntimeError('forge-gitlab：提交范围无效 '+json.dumps(基址+'..'+头,ensure_ascii=False))
        def 读文本(提交:str,路径:str)->str|托管失败:
            return 读取文件文本(自身.接口,引用,提交,路径,信号)
        return 对外(比较补丁(自身.接口,引用,基址,头,读文本,信号))

    def 合并基址(自身,引用:dict,基址:str,头:str,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 对外(失败)
        if not 是提交(基址) or not 是提交(头):
            raise RuntimeError('forge-gitlab：提交范围无效 '+json.dumps(基址+'..'+头,ensure_ascii=False))
        return 对外(读取合并基址(自身.接口,引用,基址,头,信号))

    def 读评审(自身,引用:dict,头提交:str,信号:object=None)->object:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 对外(失败)
        return 对外(读取评审线程(
            自身.接口,引用,头提交,自身.限额,
            lambda 文件:自身.位置补丁(引用,文件,信号),信号,
        ))

    def 状态(自身,引用表:list,作业数:int,信号:object=None,全部作业:bool=False)->dict:
        结果={}
        宿主=引用表[0]['repository']['host']
        变量={'jobs':作业数}
        for 序号,引用 in enumerate(引用表):
            变量['p'+str(序号)]=核对项目(引用)
            变量['i'+str(序号)]=str(引用['number'])
        读=自身.接口.graphql(宿主,状态查询(len(引用表)),变量,信号)
        if not 读['ok']:
            if isinstance(读['failure'],托管过大) and len(引用表)>1:
                半= (len(引用表)+1)//2
                for 部分 in (引用表[:半],引用表[半:]):
                    结果.update(自身.状态(部分,作业数,信号,全部作业))
                return 结果
            for 引用 in 引用表:
                结果[变更请求键(引用)]=读['failure']
            return 结果
        数据=读['body']
        for 序号,引用 in enumerate(引用表):
            键=变更请求键(引用)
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
                {'path':核对项目(引用),'iid':str(引用['number']),'cursor':游标},信号,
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
        if 需要合并检查(节点):
            自身.接口.rest(引用['repository']['host'],合并请求路径(引用),信号)
        关闭=自身.关闭议题(引用,节点.get('updatedAt'),信号)
        return 做成快照({
            'ref':引用,
            'fastForwardOnly':仅快进,
            'node':节点,
            'jobs':作业,
            'jobsTruncated':bool(页 and 页.get('hasNextPage')),
            'closingIssues':关闭['issues'],
            'closingIssuesTruncated':关闭['truncated'],
        })

    def 关闭议题(自身,引用:dict,更新时刻:object,信号:object)->dict:
        键=变更请求键(引用)
        保留=自身.关闭缓存.get(键)
        if 保留 is not None and 保留['updatedAt']==更新时刻:
            return 保留
        读=自身.接口.rest(
            引用['repository']['host'],
            合并请求路径(引用)+'/closes_issues?per_page='+str(关闭议题上限+1),信号,
        )
        列表=关闭议题列表(读['body'],关闭议题上限) if 读['ok'] else None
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
        键=变更请求键(引用)+':'+文件['baseSha']+'..'+文件['headSha']+':'+文件['newPath']
        def 填充()->dict|None:
            def 文本(提交:str,路径:str)->str|None:
                读=读取文件文本(自身.接口,引用,提交,路径,信号)
                if isinstance(读,str):
                    return 读
                if isinstance(读,托管找不到):
                    return ''
                return None
            之前=文本(文件['baseSha'],文件['oldPath'])
            之后=文本(文件['headSha'],文件['newPath'])
            if 之前 is None or 之后 is None:
                return None
            差异=文本补丁('a/'+文件['oldPath'],'b/'+文件['newPath'],之前,之后)
            return {文件['newPath']:{'oldPath':文件['oldPath'],'newPath':文件['newPath'],'diff':差异}}
        文件表=自身.缓存(键,填充)
        if 文件表 is None:
            return None
        项=文件表.get(文件['newPath'])
        return None if 项 is None else 项.get('diff')

    def 版本文件(自身,引用:dict,版本号:object,信号:object)->dict|None:
        def 填充()->dict|None:
            def 读文本(提交:str,路径:str)->str|托管失败:
                return 读取文件文本(自身.接口,引用,提交,路径,信号)
            文件=版本文件差异(自身.接口,引用,版本号,读文本,信号)
            if 文件 is None:
                return None
            结果={}
            for 项 in 文件:
                结果[项['oldPath']]=项
                结果[项['newPath']]=项
            return 结果
        return 自身.缓存(变更请求键(引用)+'@'+str(版本号),填充)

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
