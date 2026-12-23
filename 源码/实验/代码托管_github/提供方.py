'GitHub 提供方：网址、按宿主分组的读取，以及失败分类'
from __future__ import annotations
from collections.abc import Callable as 可调用
import json,re
from urllib.parse import quote
from ..代码托管 import (
    变更请求键,托管失败,托管要登录,托管过大,托管已变,托管找不到,
    托管不可用,托管被拒,成结果,
)
from .命令行 import (
    命令不可用错误,命令超时错误,命令输出超限错误,
)
from .查询 import (
    头查询,检查查询,有查询字段,快照查询,映射头响应,映射快照响应,映射检查页,
)
from .评审 import 提交github评审
from .网址 import 核对仓库,解析远端网址,解析拉取请求网址

__all__=['做成字典']

认证=re.compile(r'gh auth login|authentication|bad credentials|HTTP 401',re.I)
HTTP状态=re.compile(r'\(HTTP ([0-9]{3})\)')
过大词=re.compile(r'\btoo_large\b')
拉取未找到=re.compile(r'could not resolve to a pullrequest',re.I)
提交正则=re.compile(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$',re.I)

def 解析json(文本:str)->object|None:
    '解析 gh 打出的 JSON。请求在 GitHub 回答前失败时，输出不是 JSON，返回 None'
    try:
        return json.loads(文本)
    except json.JSONDecodeError:
        return None

def 首行(文本:object)->str|None:
    '第一行非空诊断。没有则 None'
    if not isinstance(文本,str):
        return None
    for 文本行 in 文本.split('\n'):
        文本行=文本行.strip()
        if len(文本行)>0:
            return 文本行
    return None

def 宿主消息(标准输出:str)->str|None:
    'gh api 失败时 JSON 正文里的 message。空白则不用'
    体=解析json(标准输出)
    if not isinstance(体,dict) or not isinstance(体.get('message'),str):
        return None
    if len(体['message'].strip())==0:
        return None
    return 体['message']

def 拒绝原因(输出:dict)->dict:
    'GitHub 的 message，否则第一行诊断，并带上它点名的 HTTP 状态'
    消息=宿主消息(输出['stdout'])
    if 消息 is None:
        消息=首行(输出['stderr'])
    if 消息 is None:
        消息='gh 以退出码 '+str(输出['exitCode'])+' 结束'
    匹配=HTTP状态.search(输出['stderr'])
    return {'message':消息,'status':None if 匹配 is None else 匹配.group(1)}

def 响应失败(输出:dict,体:object)->托管失败:
    '没有 GraphQL 字段时的失败。认证诊断是 unauthenticated，其余是 unavailable'
    细节=None
    if isinstance(体,dict) and isinstance(体.get('message'),str):
        细节=首行(体['message'])
    消息=首行(输出['stderr'])
    if 消息 is None:
        消息=细节
    if 消息 is None:
        消息='GitHub 响应不符合预期' if 输出['exitCode']==0 else 'gh 以退出码 '+str(输出['exitCode'])+' 结束'
    种类=托管要登录 if 认证.search(消息) else 托管不可用
    return 种类(消息)

def 编码路径(路径:str)->str:
    '路径按段做百分号编码，供 API 路径和网页使用'
    return '/'.join(quote(段,safe="-_.!~*'()") for 段 in 路径.split('/'))

def 整数文本(数值:int|float)->str:
    '整数收成十进制文本。1.0 收成 1'
    return str(int(数值))

class github提供方:
    '通过 gh 读取 GitHub 与 GitHub Enterprise 的拉取请求'
    def __init__(自身,运行:可调用,宿主列表:tuple,最大输出字节:int):
        '记下运行器、小写后的宿主名单，以及一次完整检查读取的 JSON 字节上限'
        自身.运行=运行
        自身.宿主={宿主.lower() for 宿主 in 宿主列表}
        自身.最大输出字节=最大输出字节

    def 从远端找仓库(自身,网址:str)->dict|None:
        '配置过的宿主上的 Git 远端返回仓库，否则 None'
        位置=解析远端网址(网址)
        if 位置 is None or 位置['host'] not in 自身.宿主:
            return None
        return {'forge':'github','host':位置['host'],'owner':位置['owner'],'name':位置['name']}

    def 从网址找变更请求(自身,网址:str)->dict|None:
        '配置过的宿主上的拉取请求网页返回引用，否则 None'
        解析=解析拉取请求网址(网址)
        if 解析 is None or 解析['host'] not in 自身.宿主:
            return None
        return {
            'repository':{'forge':'github','host':解析['host'],'owner':解析['owner'],'name':解析['name']},
            'number':解析['number'],
        }

    def 变更请求网址(自身,引用:dict)->str:
        '该拉取请求的规范网页，不保留编号后面的路径、查询和片段'
        仓库=引用['repository']
        return 'https://'+仓库['host']+'/'+仓库['owner']+'/'+仓库['name']+'/pull/'+str(引用['number'])

    def 抓取(自身,引用表:list,信号:object)->dict:
        '按宿主分组读取快照。未配置的宿主直接记为不可用，不调用 gh'
        按宿主={}
        结果={}
        for 引用 in 引用表:
            失败=自身.宿主失败(引用['repository']['host'])
            if 失败 is not None:
                结果[变更请求键(引用)]=失败
                continue
            按宿主.setdefault(引用['repository']['host'],[]).append(引用)
        for 宿主,一组 in 按宿主.items():
            for 请求键,结果项 in 自身.抓取宿主(宿主,一组,信号,False).items():
                结果[请求键]=结果项
        return 结果

    def 抓取检查(自身,引用:dict,信号:object)->object:
        '读完该拉取请求的检查。未配置的宿主不调用 gh。取消继续向外抛'
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 失败
        try:
            结果=自身.抓取宿主(引用['repository']['host'],[引用],信号,True)
            return 结果[变更请求键(引用)]
        except Exception as 错误:
            if isinstance(错误,命令输出超限错误):
                return 托管过大(str(错误))
            if isinstance(错误,(命令不可用错误,命令超时错误)):
                return 托管不可用(str(错误))
            raise

    def 按头查找(自身,仓库:dict,分支:str,信号:object)->list:
        '该分支上打开的、非 fork 的拉取请求，最多 20 个。默认分支返回空列表'
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            raise RuntimeError(失败.消息)
        输出=自身.运行([
            'api','graphql','--hostname',仓库['host'],
            '-f','query='+头查询,
            '-f','owner='+仓库['owner'],
            '-f','name='+仓库['name'],
            '-f','branch='+分支,
        ],信号)
        体=解析json(输出['stdout'])
        if not 有查询字段(体):
            raise RuntimeError('forge-github：查找 head 分支失败：'+响应失败(输出,体).消息)
        return 映射头响应(体,仓库,分支)

    def 标为可评审(自身,引用:dict,信号:object)->托管失败|None:
        '把草稿标成可评审。已经可评审的保持可评审'
        仓库=核对仓库(引用)
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            return 托管被拒(失败.消息)
        return 自身.动作(['pr','ready',整数文本(引用['number']),'--repo',仓库['host']+'/'+仓库['owner']+'/'+仓库['name']],信号)

    def 合并(自身,引用:dict,请求:dict,信号:object)->托管失败|None:
        '头提交仍是请求里的 SHA 时合并。新提交到达后 GitHub 拒绝，记为 stale'
        仓库=核对仓库(引用)
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            return 托管被拒(失败.消息)
        if 提交正则.fullmatch(请求['headSha']) is None:
            raise RuntimeError('forge-github：head 提交无效 '+json.dumps(请求['headSha'],ensure_ascii=False))
        return 自身.动作([
            'api','--hostname',仓库['host'],'--method','PUT',
            'repos/'+仓库['owner']+'/'+仓库['name']+'/pulls/'+整数文本(引用['number'])+'/merge',
            '-f','merge_method='+请求['method'],'-f','sha='+请求['headSha'],
        ],信号)

    def 差异(自身,引用:dict,信号:object)->str|托管失败:
        '读取 gh pr diff 打出的统一差异'
        仓库=核对仓库(引用)
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            return 失败
        return 自身.读取(['pr','diff',整数文本(引用['number']),'--repo',仓库['host']+'/'+仓库['owner']+'/'+仓库['name'],'--color','never'],信号)

    def 文件文本(自身,引用:dict,提交:str,路径:str,信号:object)->str|托管失败:
        '用原始媒体类型读取该仓库某次提交上的文件。提交必须是完整的 40 或 64 位十六进制'
        仓库=核对仓库(引用)
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            return 失败
        if 提交正则.fullmatch(提交) is None:
            raise RuntimeError('forge-github: invalid commit '+json.dumps(提交,ensure_ascii=False))
        return 自身.读取([
            'api','--hostname',仓库['host'],'-H','Accept: application/vnd.github.raw+json',
            'repos/'+仓库['owner']+'/'+仓库['name']+'/contents/'+编码路径(路径)+'?ref='+提交,
        ],信号)

    def 文件网址(自身,引用:dict,提交:str,路径:str)->str:
        '该文件在该提交上的网页。路径按段编码'
        仓库=引用['repository']
        return 'https://'+仓库['host']+'/'+仓库['owner']+'/'+仓库['name']+'/blob/'+提交+'/'+编码路径(路径)

    def 就绪(自身,宿主:str,信号:object)->dict:
        'gh auth status。退出码 0 为 ready，其他退出码为 unauthenticated，无法启动为 unavailable'
        失败=自身.宿主失败(宿主)
        if 失败 is not None:
            return {'state':'unavailable','message':失败.消息}
        try:
            输出=自身.运行(['auth','status','--hostname',宿主],信号)
        except 命令不可用错误 as 错误:
            return {'state':'unavailable','message':str(错误)}
        if 输出['exitCode']==0:
            return {'state':'ready','message':None}
        消息=首行(输出['stderr'])
        if 消息 is None:
            消息=首行(输出['stdout'])
        if 消息 is None:
            消息='gh 尚未登录 '+宿主
        return {'state':'unauthenticated','message':消息}

    def 提交评审(自身,引用:dict,请求:dict,信号:object)->dict:
        '未配置的宿主不调用 gh。其余交给评审提交'
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 成结果(托管被拒(失败.消息))
        return 提交github评审(自身.运行,引用,请求,信号)

    def 读取(自身,参数:list,信号:object)->str|托管失败:
        '跑一条只读命令。无法启动、超限和超时收成失败，其余拒绝按状态分类'
        try:
            输出=自身.尝试(参数,信号)
        except 命令输出超限错误 as 错误:
            return 托管过大(str(错误))
        except 命令超时错误 as 错误:
            return 托管不可用(str(错误))
        if isinstance(输出,命令不可用错误):
            return 托管不可用(str(输出))
        if 输出['exitCode']==0:
            return 输出['stdout']
        原因=拒绝原因(输出)
        if 认证.search(输出['stderr']):
            return 托管要登录(原因['message'])
        if 过大词.search(输出['stderr']) or 过大词.search(输出['stdout']):
            return 托管过大(原因['message'])
        找不到=原因['status']=='404' or 拉取未找到.search(输出['stderr']) is not None
        种类=托管找不到 if 找不到 else 托管不可用
        return 种类(原因['message'])

    def 动作(自身,参数:list,信号:object)->托管失败|None:
        '跑一条会改远端的命令。409 是 stale，认证诊断是 unauthenticated'
        输出=自身.尝试(参数,信号)
        if isinstance(输出,命令不可用错误):
            return 托管被拒(str(输出))
        if 输出['exitCode']==0:
            return None
        原因=拒绝原因(输出)
        if 原因['status']=='409':
            return 托管已变(原因['message'])
        if 认证.search(输出['stderr']):
            return 托管要登录(原因['message'])
        return 托管被拒(原因['message'])

    def 尝试(自身,参数:list,信号:object)->dict|命令不可用错误:
        '跑一条 gh。无法启动时返回该错误，其他异常继续抛出'
        try:
            return 自身.运行(参数,信号)
        except 命令不可用错误 as 错误:
            return 错误

    def 宿主失败(自身,宿主:str)->托管失败|None:
        '宿主在配置里则 None，否则是不可用'
        if 宿主.lower() in 自身.宿主:
            return None
        return 托管不可用('forge-github：主机 '+json.dumps(宿主,ensure_ascii=False)+' 未配置')

    def 抓取宿主(自身,宿主:str,引用表:list,信号:object,完整检查:bool)->dict:
        '一个宿主一条快照查询。完整检查才翻页，并且所有 JSON 的 UTF-8 字节加在一起'
        #先跑一条快照查询；只要第一页就直接映射
        查询=快照查询(引用表)
        输出=自身.运行(['api','graphql','--hostname',宿主,'-f','query='+查询['document']],信号)
        体=解析json(输出['stdout'])
        if not 完整检查 and 有查询字段(体):
            return 映射快照响应(体,查询)
        #完整检查才翻页，JSON 字节加在一起，超了就 too-large
        字节=len(输出['stdout'].encode('utf-8'))
        过大=托管过大('GitHub 检查详情超过了输出大小上限')
        if 字节>自身.最大输出字节:
            return {变更请求键(引用):过大 for 引用 in 查询['targets'].values()}
        if 有查询字段(体):
            字节箱=[字节]

            def 读检查(标识:str,游标:str)->dict:
                '按第一次响应钉住的汇总节点继续翻页'
                try:
                    页=自身.运行([
                        'api','graphql','--hostname',宿主,
                        '-f','query='+检查查询,'-f','id='+str(标识),'-f','cursor='+游标,
                    ],信号)
                except Exception as 错误:
                    if isinstance(错误,命令输出超限错误):
                        return {'ok':False,'failure':托管过大(str(错误))}
                    if isinstance(错误,(命令不可用错误,命令超时错误)):
                        return {'ok':False,'failure':托管不可用(str(错误))}
                    raise
                字节箱[0]+=len(页['stdout'].encode('utf-8'))
                if 字节箱[0]>自身.最大输出字节:
                    return {'ok':False,'failure':过大}
                页体=解析json(页['stdout'])
                if 有查询字段(页体):
                    return 映射检查页(页体)
                return {'ok':False,'failure':响应失败(页,页体)}

            return 映射快照响应(体,查询,读检查)
        失败=响应失败(输出,体)
        return {变更请求键(引用):失败 for 引用 in 查询['targets'].values()}

def 做成字典(运行:可调用,宿主列表:tuple,最大输出字节:int)->dict:
    '把 gh 运行器收成代码托管注册表要的提供方 dict'
    实现=github提供方(运行,宿主列表,最大输出字节)
    return {
        'forge':'github',
        'repositoryFromRemote':实现.从远端找仓库,
        'changeRequestFromUrl':实现.从网址找变更请求,
        'changeRequestUrl':实现.变更请求网址,
        'fetch':实现.抓取,
        'fetchChecks':实现.抓取检查,
        'findByHead':实现.按头查找,
        'markReady':实现.标为可评审,
        'merge':实现.合并,
        'diff':实现.差异,
        'fileText':实现.文件文本,
        'fileUrl':实现.文件网址,
        'readiness':实现.就绪,
        'submitReview':实现.提交评审,
    }
