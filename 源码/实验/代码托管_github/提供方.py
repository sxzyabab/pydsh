'GitHub 提供方：网址、按宿主分组的读取，以及失败分类'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,re
lazy from urllib.parse import quote,urlparse
lazy from ..代码托管 import (
    变更请求键工具,托管失败,托管要登录,托管过大,托管已变,托管找不到,
    托管不可用,托管被拒,托管未定,托管失败工具,
)
lazy from .命令行 import (
    命令不可用错误,命令超时错误,命令输出超限错误,
)
lazy from .查询 import 头查询,检查查询,拉取请求字段,查询校验工具
lazy from .评审 import 评审工具,事件表
lazy from .网址 import 网址工具

__all__=['github提供方']

认证=re.compile(r'gh auth login|authentication|bad credentials|HTTP 401',re.I)
HTTP状态=re.compile(r'\(HTTP ([0-9]{3})\)')
过大词=re.compile(r'\btoo_large\b')
拉取未找到=re.compile(r'could not resolve to a pullrequest',re.I)
提交正则=re.compile(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$',re.I)
仓库字段='squashMergeAllowed mergeCommitAllowed rebaseMergeAllowed viewerPermission viewerDefaultMergeMethod'

class github输出工具:
    'gh 输出解析、失败分类与路径编码'
    @staticmethod
    def 解析json(文本:str)->object|None:
        '解析 gh 打出的 JSON。请求在 GitHub 回答前失败时，输出不是 JSON，返回 None'
        try:
            return json.loads(文本)
        except json.JSONDecodeError:
            return None

    @staticmethod
    def 首行(文本:object)->str|None:
        '第一行非空诊断。没有则 None'
        if not isinstance(文本,str):
            return None
        for 文本行 in 文本.split('\n'):
            文本行=文本行.strip()
            if len(文本行)>0:
                return 文本行
        return None

    @staticmethod
    def 拒绝原因(输出:dict)->dict:
        'GitHub 的 message，否则第一行诊断，并带上它点名的 HTTP 状态'
        体=github输出工具.解析json(输出['stdout'])
        if not isinstance(体,dict) or not isinstance(体.get('message'),str):
            消息=None
        elif len(体['message'].strip())==0:
            消息=None
        else:
            消息=体['message']
        if 消息 is None:
            消息=github输出工具.首行(输出['stderr'])
        if 消息 is None:
            消息='gh 以退出码 '+str(输出['exitCode'])+' 结束'
        匹配=HTTP状态.search(输出['stderr'])
        return {'message':消息,'status':None if 匹配 is None else 匹配.group(1)}

    @staticmethod
    def 响应失败(输出:dict,体:object)->托管失败:
        '没有 GraphQL 字段时的失败。认证诊断是 unauthenticated，其余是 unavailable'
        细节=None
        if isinstance(体,dict) and isinstance(体.get('message'),str):
            细节=github输出工具.首行(体['message'])
        消息=github输出工具.首行(输出['stderr'])
        if 消息 is None:
            消息=细节
        if 消息 is None:
            消息='GitHub 响应不符合预期' if 输出['exitCode']==0 else 'gh 以退出码 '+str(输出['exitCode'])+' 结束'
        种类=托管要登录 if 认证.search(消息) else 托管不可用
        return 种类(消息)

    @staticmethod
    def 编码路径(路径:str)->str:
        '路径按段做百分号编码，供 API 路径和网页使用'
        return '/'.join(quote(段,safe="-_.!~*'()") for 段 in 路径.split('/'))

    @staticmethod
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
            部分=路径.split('/')
            if len(部分)!=2:
                位置=None
            else:
                主人,名称=部分
                if not 网址工具.是段名(主人) or not 网址工具.是段名(名称):
                    位置=None
                else:
                    位置={'host':匹配.group(1).lower(),'owner':主人,'name':名称}
        if 位置 is None or 位置['host'] not in 自身.宿主:
            return None
        return {'forge':'github','host':位置['host'],'owner':位置['owner'],'name':位置['name']}

    def 从网址找变更请求(自身,网址:str)->dict|None:
        '配置过的宿主上的拉取请求网页返回引用，否则 None'
        匹配=re.fullmatch(r'https?://([^/]+)/([^/]+)/([^/]+)/pull/([0-9]+)(?:[/?#].*)?',网址.strip(),re.I)
        if 匹配 is None:
            解析=None
        else:
            宿主,主人,名称,数字文本=匹配.group(1),匹配.group(2),匹配.group(3),匹配.group(4)
            编号=int(数字文本)
            if not 网址工具.是段名(主人) or not 网址工具.是段名(名称) or 编号<=0:
                解析=None
            else:
                解析={'host':宿主.lower(),'owner':主人,'name':名称,'number':编号}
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
                结果[变更请求键工具.变更请求键(引用)]=失败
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
            return 结果[变更请求键工具.变更请求键(引用)]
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
        体=github输出工具.解析json(输出['stdout'])
        if not 查询校验工具.有查询字段(体):
            raise RuntimeError('forge-github：查找 head 分支失败：'+github输出工具.响应失败(输出,体).消息)
        if not isinstance(体,dict) or not isinstance(体.get('data'),dict) or 'repository' not in 体['data']:
            解析=None
        else:
            仓库节点=体['data']['repository']
            if 仓库节点 is None:
                解析={'repository':None}
            elif not isinstance(仓库节点,dict) or 'defaultBranchRef' not in 仓库节点 or 'pullRequests' not in 仓库节点:
                解析=None
            else:
                默认=仓库节点['defaultBranchRef']
                if 默认 is not None:
                    if not isinstance(默认,dict) or not isinstance(默认.get('name'),str):
                        解析=None
                    else:
                        默认={'name':默认['name']}
                        拉取=仓库节点['pullRequests']
                        if not isinstance(拉取,dict) or not isinstance(拉取.get('nodes'),list):
                            解析=None
                        else:
                            节点=[]
                            坏=False
                            for 拉取项 in 拉取['nodes']:
                                if not isinstance(拉取项,dict) or type(拉取项.get('number')) is not int or not isinstance(拉取项.get('isCrossRepository'),bool):
                                    坏=True
                                    break
                                节点.append({'number':拉取项['number'],'isCrossRepository':拉取项['isCrossRepository']})
                            if 坏:
                                解析=None
                            else:
                                解析={'repository':{'defaultBranchRef':默认,'pullRequests':{'nodes':节点}}}
                else:
                    拉取=仓库节点['pullRequests']
                    if not isinstance(拉取,dict) or not isinstance(拉取.get('nodes'),list):
                        解析=None
                    else:
                        节点=[]
                        坏=False
                        for 拉取项 in 拉取['nodes']:
                            if not isinstance(拉取项,dict) or type(拉取项.get('number')) is not int or not isinstance(拉取项.get('isCrossRepository'),bool):
                                坏=True
                                break
                            节点.append({'number':拉取项['number'],'isCrossRepository':拉取项['isCrossRepository']})
                        if 坏:
                            解析=None
                        else:
                            解析={'repository':{'defaultBranchRef':默认,'pullRequests':{'nodes':节点}}}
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

    def 标为可评审(自身,引用:dict,信号:object)->托管失败|None:
        '把草稿标成可评审。已经可评审的保持可评审'
        仓库=网址工具.核对仓库(引用)
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            return 托管被拒(失败.消息)
        return 自身.动作(['pr','ready',github输出工具.整数文本(引用['number']),'--repo',仓库['host']+'/'+仓库['owner']+'/'+仓库['name']],信号)

    def 合并(自身,引用:dict,请求:dict,信号:object)->托管失败|None:
        '头提交仍是请求里的 SHA 时合并。新提交到达后 GitHub 拒绝，记为 stale'
        仓库=网址工具.核对仓库(引用)
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            return 托管被拒(失败.消息)
        if 提交正则.fullmatch(请求['headSha']) is None:
            raise RuntimeError('forge-github：head 提交无效 '+json.dumps(请求['headSha'],ensure_ascii=False))
        return 自身.动作([
            'api','--hostname',仓库['host'],'--method','PUT',
            'repos/'+仓库['owner']+'/'+仓库['name']+'/pulls/'+github输出工具.整数文本(引用['number'])+'/merge',
            '-f','merge_method='+请求['method'],'-f','sha='+请求['headSha'],
        ],信号)

    def 差异(自身,引用:dict,信号:object)->str|托管失败:
        '读取 gh pr diff 打出的统一差异'
        仓库=网址工具.核对仓库(引用)
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            return 失败
        return 自身.读取(['pr','diff',github输出工具.整数文本(引用['number']),'--repo',仓库['host']+'/'+仓库['owner']+'/'+仓库['name'],'--color','never'],信号)

    def 文件文本(自身,引用:dict,提交:str,路径:str,信号:object)->str|托管失败:
        '用原始媒体类型读取该仓库某次提交上的文件。提交必须是完整的 40 或 64 位十六进制'
        仓库=网址工具.核对仓库(引用)
        失败=自身.宿主失败(仓库['host'])
        if 失败 is not None:
            return 失败
        if 提交正则.fullmatch(提交) is None:
            raise RuntimeError('forge-github: invalid commit '+json.dumps(提交,ensure_ascii=False))
        return 自身.读取([
            'api','--hostname',仓库['host'],'-H','Accept: application/vnd.github.raw+json',
            'repos/'+仓库['owner']+'/'+仓库['name']+'/contents/'+github输出工具.编码路径(路径)+'?ref='+提交,
        ],信号)

    def 文件网址(自身,引用:dict,提交:str,路径:str)->str:
        '该文件在该提交上的网页。路径按段编码'
        仓库=引用['repository']
        return 'https://'+仓库['host']+'/'+仓库['owner']+'/'+仓库['name']+'/blob/'+提交+'/'+github输出工具.编码路径(路径)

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
        消息=github输出工具.首行(输出['stderr'])
        if 消息 is None:
            消息=github输出工具.首行(输出['stdout'])
        if 消息 is None:
            消息='gh 尚未登录 '+宿主
        return {'state':'unauthenticated','message':消息}

    def 提交评审(自身,引用:dict,请求:dict,信号:object)->dict:
        '未配置的宿主不调用 gh。其余交给评审提交'
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 托管失败工具.成结果(托管被拒(失败.消息))
        运行=自身.运行
        #先读当前 head；变了或已关闭就不再写
        仓库=网址工具.核对仓库(引用)
        宿主=仓库['host']
        端点='repos/'+仓库['owner']+'/'+仓库['name']+'/pulls/'+str(int(引用['number']))
        正在写=False
        try:
            读出=运行(['api','--hostname',宿主,端点],信号)
            if 读出['exitCode']!=0:
                return 评审工具.评审失败(读出,False)
            体=json.loads(读出['stdout'])
            if not isinstance(体,dict):
                raise ValueError('拉取请求不是对象')
            请求头=体.get('head')
            if not isinstance(请求头,dict) or not isinstance(请求头.get('sha'),str):
                raise ValueError('拉取请求缺少 head')
            if not isinstance(体.get('state'),str):
                raise ValueError('拉取请求缺少状态')
            当前={'sha':请求头['sha'],'state':体['state']}
            if 当前['sha']!=请求['headSha']:
                return 托管失败工具.成结果(托管已变('拉取请求的 head 已改变'))
            if 当前['state']!='open':
                return 托管失败工具.成结果(托管被拒('拉取请求不是打开状态'))
            if 请求['kind']=='comment':
                正文={'commit_id':请求['headSha']}
                正文.update(评审工具.行内(请求['comment']))
                后缀='comments'
            else:
                正文={
                    'commit_id':请求['headSha'],
                    'event':事件表[请求['event']],
                    'body':请求['body'],
                    'comments':[评审工具.行内(评论项) for 评论项 in 请求['comments']],
                }
                后缀='reviews'
            #写出去之后不再重试；超时和认不出的回执算 unknown
            正在写=True
            输出=运行(
                ['api','--hostname',宿主,'--method','POST',端点+'/'+后缀,'--input','-'],
                信号,
                json.dumps(正文,ensure_ascii=False,separators=(',',':')),
            )
            if 输出['exitCode']!=0:
                return 评审工具.评审失败(输出,True)
            回执=json.loads(输出['stdout'])
            if not isinstance(回执,dict) or not isinstance(回执.get('html_url'),str):
                raise ValueError('GitHub 返回了无效的评审网址')
            地址=urlparse(回执['html_url'])
            主机=地址.hostname.lower() if isinstance(地址.hostname,str) else ''
            if 地址.scheme=='https' and 地址.port not in (None,443):
                主机=主机+':'+str(地址.port)
            if 地址.scheme!='https' or 主机!=宿主:
                raise RuntimeError('GitHub 返回了无效的评审网址')
            return {'ok':True,'url':回执['html_url']}
        except Exception as 错误:
            不明=正在写 and not isinstance(错误,命令不可用错误)
            种类=托管未定 if 不明 else 托管被拒
            if isinstance(错误,BaseException):
                文本=str(错误)
            else:
                文本=str(错误)
            return 托管失败工具.成结果(种类(文本))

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
        原因=github输出工具.拒绝原因(输出)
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
        原因=github输出工具.拒绝原因(输出)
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
        仓库表={}
        for 引用 in 引用表:
            仓库=网址工具.核对仓库(引用)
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
        查询={'document':文档,'targets':目标}
        输出=自身.运行(['api','graphql','--hostname',宿主,'-f','query='+查询['document']],信号)
        体=github输出工具.解析json(输出['stdout'])
        if not 完整检查 and 查询校验工具.有查询字段(体):
            return 查询校验工具.映射快照响应(体,查询)
        #完整检查才翻页，JSON 字节加在一起，超了就 too-large
        字节=len(输出['stdout'].encode('utf-8'))
        过大=托管过大('GitHub 检查详情超过了输出大小上限')
        if 字节>自身.最大输出字节:
            return {变更请求键工具.变更请求键(引用):过大 for 引用 in 查询['targets'].values()}
        if 查询校验工具.有查询字段(体):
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
                页体=github输出工具.解析json(页['stdout'])
                if 查询校验工具.有查询字段(页体):
                    try:
                        if not isinstance(页体,dict):
                            raise ValueError('响应不是对象')
                        错误=[]
                        if 'errors' in 页体:
                            if not isinstance(页体['errors'],list):
                                raise ValueError('errors 不是列表')
                            for 错误项 in 页体['errors']:
                                if not isinstance(错误项,dict) or not isinstance(错误项.get('message'),str):
                                    raise ValueError('错误没有 message')
                                错误.append({'message':错误项['message']})
                        节点=None
                        if 'data' in 页体 and 页体['data'] is not None:
                            数据=页体['data']
                            if not isinstance(数据,dict) or 'node' not in 数据:
                                raise ValueError('data 不完整')
                            if 数据['node'] is not None:
                                if not isinstance(数据['node'],dict):
                                    raise ValueError('node 不是对象')
                                节点={'contexts':查询校验工具.读检查页(数据['node']['contexts'])}
                        解析={'errors':错误,'node':节点}
                    except (TypeError,ValueError,KeyError):
                        return {'ok':False,'failure':托管不可用('GitHub 检查页不符合预期')}
                    if 解析['errors']:
                        return {'ok':False,'failure':托管不可用(解析['errors'][0]['message'])}
                    if 解析['node'] is None:
                        return {'ok':False,'failure':托管不可用('GitHub 检查页不可用')}
                    return {'ok':True,'page':解析['node']['contexts']}
                return {'ok':False,'failure':github输出工具.响应失败(页,页体)}

            return 查询校验工具.映射快照响应(体,查询,读检查)
        失败=github输出工具.响应失败(输出,体)
        return {变更请求键工具.变更请求键(引用):失败 for 引用 in 查询['targets'].values()}
