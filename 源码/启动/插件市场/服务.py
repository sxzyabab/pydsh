'已配置插件索引的市场服务：获取、缓存、搜索、详情与详情文件路由'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os,threading
from dataclasses import dataclass as 数据类,replace as 换字段
import urllib.request,urllib.error,urllib.parse
from ...依赖.schemastery import 字符串字段,自然数字段,正整数字段,列表字段,枚举字段
from ...依赖.cordis import 服务
from ...基础设施.通用工具 import 当前毫秒
from ...工具.超时 import 定时器延迟上限毫秒
from ...工具.插件详情 import 详情失败,详情失败码,语言链,npm文件来源,npm文件来源顺序,npm文件
from ..app启动 import 获取dsh运行时版本#与安装时相同的运行时版本
from .市场条目 import 条目于,注册表主机
from .异常 import 插件市场错误
from .索引.网址 import 规范化索引网址,序列化网址
from .索引.解析 import 在线程解析索引
from .索引.搜索 import 市场搜索
from .详情 import 仓库缓存,详情读取器,仓库于,仓库文件,等到结果,详情位置,仓库读取选项,克隆选项,详情限度
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['插件市场','配置']#仅中文公开名

详情文件路径='/api/plugin-market/detail-file'#图片路由
公共注册表=set(['registry.npmjs.org','registry.npmmirror.com'])#公共 npm 文件 CDN 能提供的注册表
页上限=100#search 一页最多这么个
最大原因=4#原因链到此截断

索引字段=列表字段(字符串字段(格式=r'^https?://\S+$'),默认值=[])#显示顺序
索引字段.meta={'volatile':True}#设置和 setIndexes 不重挂服务
配置={#部署配置，键是配置文件里的英文名
    'indexes':索引字段,
    'fetchTimeoutMs':正整数字段(默认值=15000,最大=定时器延迟上限毫秒),
    'maxBytes':正整数字段(默认值=128*1024*1024),#索引正文上限
    'cacheTtlMs':自然数字段(默认值=600000),#成功文档、详情和默认分支提交
    'detailMaxBytes':正整数字段(默认值=1024*1024),
    'detailImageMaxBytes':正整数字段(默认值=5*1024*1024),
    'detailRepositoryMaxBytes':正整数字段(默认值=50*1024*1024),#一条 Git 命令的增量
    'detailCacheMaxBytes':正整数字段(默认值=500*1024*1024),#部分克隆总量
    'detailCacheDir':字符串字段(可空=True),#相对配置档；没有配置档时必须绝对
    'detailGitTimeoutMs':正整数字段(默认值=60000,最大=定时器延迟上限毫秒),#克隆回退的一条命令
    'detailNpmFileSources':列表字段(枚举字段(*tuple(npm文件来源)),最小数量=1,默认值=list(npm文件来源)),#npm 文件 CDN
    'detailGitlabHosts':列表字段(字符串字段(),默认值=['gitlab.com']),#GitLab 文件 API
}

class 拒绝重定向(urllib.request.HTTPRedirectHandler):
    '索引获取遇重定向直接失败。仓库探测把 3xx 留在本次响应'
    def redirect_request(自身,请求对象:object,响应:object,状态码:object,消息:object,响应头:object,新网址:object):
        '不跟随'
        raise RuntimeError('重定向模式设为报错')#交给获取失败

def 读取易失(字段:object)->object:
    '易失配置在加载器里带无参 get；列表和字符串原样返回'
    读取=getattr(字段,'get',None)
    if callable(读取) and not isinstance(字段,(str,bytes,list,dict,tuple)):
        return 读取()
    return 字段

def 错误消息(错误:object)->str:
    '确切诊断，含不是异常的失败'
    if isinstance(错误,BaseException):
        消息=getattr(错误,'message',None)#本包错误把说明放在 args 里
        if isinstance(消息,str) and 消息!='':
            return 消息
        if len(错误.args)>0:
            return str(错误.args[0])
    return str(错误)

def 原因链(错误:object,深度:int=0)->str:
    '带上 cause。再深或成环就停'
    原因=错误.__cause__ if isinstance(错误,BaseException) else None
    if 原因 is not None and 深度<最大原因:
        return 错误消息(错误)+': '+原因链(原因,深度+1)
    return 错误消息(错误)

def 解析缓存目录(配置档:object,配置目录:object)->str:
    '有配置档时相对其目录。没有配置档则必须已经是绝对路径'
    if 配置档 is None:
        if not isinstance(配置目录,str) or not os.path.isabs(配置目录):
            raise RuntimeError('plugin-market: 服务在没有 dsh 配置档下运行时，detailCacheDir 必须是绝对路径')#比对用原文
        return 配置目录
    相对=配置目录 if isinstance(配置目录,str) and 配置目录!='' else os.path.join('.plugin-market','repositories')
    if os.path.isabs(相对):
        return 相对
    return os.path.abspath(os.path.join(配置档['dir'],相对))

def 详情文件响应(结局:object,缓存控制:str)->dict:
    '连接路由要的状态、头和正文。图片私有缓存，失败不缓存'
    安全={#SVG 不能在已认证源上跑脚本
        'X-Content-Type-Options':'nosniff',
        'Content-Security-Policy':"sandbox; default-src 'none'; style-src 'unsafe-inline'",
    }
    if isinstance(结局,dict):
        状态=200
        正文=bytes(结局['bytes'])
        类型=结局['mediaType']
        缓存=缓存控制
    elif 结局 is None:
        状态=404
        正文='not found'#比对用正文
        类型='text/plain; charset=utf-8'
        缓存='no-store'
    else:
        失败状态={'too-large':413,'network':502,'denied':403,'git-unavailable':503,'invalid':400}
        状态=失败状态[结局]
        正文=结局
        类型='text/plain; charset=utf-8'
        缓存='no-store'
    头={'Content-Type':类型,'Cache-Control':缓存}
    头.update(安全)
    return {'status':状态,'headers':头,'body':正文}

@数据类(frozen=True)
class 进行槽:
    '同一次获取的等待事件，和交给等待者的结果盒子'
    事件:object
    盒子:dict

class 插件市场(服务):
    '获取、校验并缓存配置的市场索引，再标上本配置档的安装事实'
    依赖=['pluginManager']#装载服务
    Config=配置#框架配置槽

    def __init__(自身,上下文:上下文,配置值:dict):
        '登记 pluginMarket，并准备克隆目录、详情读取和图片路由'
        #登记服务键，记下条目、寿命和缓存表
        super().__init__(上下文,'pluginMarket')#服务键
        自身.配置=配置值
        纤程=上下文.纤程
        插件配置=纤程.插件配置 if 纤程 is not None else None
        自身.条目标识=None if 插件配置 is None else 插件配置.选项.get('id')#profile 条目 id
        自身.寿命=threading.Event()#传给读取，拆除不置位
        自身.缓存={}
        自身.进行中={}
        自身.错误={}
        自身.表锁=threading.Lock()
        配置档=上下文.get('profileContext')
        缓存目录=解析缓存目录(配置档,配置值.get('detailCacheDir'))
        #按配置建部分克隆和详情读取
        自身.仓库=仓库缓存(克隆选项(
            缓存目录,
            配置值['detailRepositoryMaxBytes'],
            配置值['detailCacheMaxBytes'],
            配置值['detailGitTimeoutMs'],
            配置值['cacheTtlMs'],
            ['https','http','ssh'],#url.<base>.insteadOf 仍可能改到 ssh
        ))
        自身.详情=详情读取器(
            详情限度(配置值['detailMaxBytes'],配置值['detailImageMaxBytes'],配置值['cacheTtlMs']),
            自身.详情仓库选项(),
        )

        #有网页服务才挂图片路由；易失更新丢掉已移除的网址
        def 接线(范围:上下文):
            '有连接才挂图片路由'
            def 登记路由()->object:
                'GET 详情旁的图片'
                def 处理(请求:object)->dict:
                    '交给本服务'
                    return 自身.提供详情文件(请求)
                return 范围.webServer.登记获取({
                    'path':详情文件路径,
                    'methods':['GET'],
                    'requestBody':'buffered',
                    'fetch':处理,
                })
            范围.副作用(登记路由,'plugin-market: '+详情文件路径)

        上下文.inject(['webServer'],接线)

        def 易变更新(*位置参数:object):
            '丢掉已从配置里移除的网址，并通告'
            已配置=set(来源['url'] for 来源 in 自身.来源() if 'error' not in 来源)
            for 网址 in list(自身.缓存.keys())+list(自身.错误.keys()):
                if 网址 not in 已配置:
                    自身.缓存.pop(网址,None)
                    自身.错误.pop(网址,None)
            上下文.广播('plugin-market/changed')

        上下文.监听('loader/volatile-update',易变更新)

        #拆除时等获取和 Git
        def 拆除工厂()->可调用:
            '拆服务时等获取和 Git'
            def 拆除():
                '等到进行中的获取和 Git 结束'
                for 进行 in list(自身.进行中.values()):
                    进行.事件.wait()
                自身.仓库.等结束()
            return 拆除

        上下文.副作用(拆除工厂,'plugin-market: disposal')

    def 列出索引(自身)->list:
        '不获取。返回每个源、上次成功的标题，以及上次失败的诊断'
        结果=[]
        for 一项 in 自身.来源():
            文档=自身.缓存.get(一项['url'])
            索引=None if 文档 is None else 文档['document']['index']
            错误=一项.get('error')
            if 错误 is None:
                错误=自身.错误.get(一项['url'])
            源行={'url':一项['url']}
            if 索引 is not None:
                源行['title']=索引['title']
                if 索引.get('description') is not None:
                    源行['description']=索引['description']
            if 错误 is not None:
                源行['error']=错误
            结果.append(源行)
        return 结果

    def 设置索引(自身,网址表:list):
        '经设置替换索引源，不重挂服务。已配置的网址保持原样'
        已配置=set(读取易失(自身.配置['indexes']))
        规范表=[]
        for 网址 in 网址表:
            if 网址 in 已配置:
                规范表.append(网址)
            else:
                规范表.append(规范化索引网址(网址))
        键表=[]
        for 网址 in 规范表:
            解析=urllib.parse.urlparse(网址)
            if 解析.scheme in ('http','https') and 解析.netloc!='':
                键表.append(序列化网址(解析))
            else:
                键表.append(网址)
        for 位置,网址 in enumerate(规范表):
            if 键表.index(键表[位置])!=位置:
                raise 插件市场错误('索引来源列出了两次：'+网址+' (plugin-market/invalid-index-url: duplicate)')
        设置=自身.ctx.get('settings')
        if 设置 is None or 自身.条目标识 is None:
            raise 插件市场错误('索引来源需要设置服务和配置档条目 (plugin-market/settings-unavailable)')
        等到结果(设置.更新(自身.条目标识,{'indexes':规范表}))

    def 搜索(自身,网址:str,查询:dict)->dict:
        '返回一页匹配插件。同一网址的并发获取共用一次'
        偏移=查询.get('offset')
        限额=查询.get('limit')
        if isinstance(偏移,bool) or not isinstance(偏移,int) or 偏移<0:
            raise 插件市场错误('offset 必须是非负整数 (plugin-market/invalid-query: offset range)')
        if isinstance(限额,bool) or not isinstance(限额,int) or 限额<1 or 限额>页上限:
            raise 插件市场错误(f'limit 必须是 1 到 {页上限} 的整数 (plugin-market/invalid-query: limit range)')
        文档=自身.取文档(网址,查询.get('refresh') is True,查询.get('fetchedAt'))
        匹配=文档['search'].选择(查询)
        页切片=匹配[偏移:偏移+限额]
        标注=自身.标注器()
        下一=偏移+len(页切片)
        索引=文档['index']
        结果={
            'url':网址,
            'title':索引['title'],
            'metadata':索引['metadata'],
            'fetchedAt':文档['fetchedAt'],
            'entries':[标注(插件) for 插件 in 页切片],
            'total':len(匹配),
            'nextOffset':下一 if 下一<len(匹配) else None,#最后一页为 null
        }
        if 索引.get('description') is not None:
            结果['description']=索引['description']
        return 结果

    def 条目(自身,网址:str,名称:str)->dict|None:
        '已配置索引里的一个插件，没列出则没有。它不是服务方法'
        插件=None
        for 候选 in 自身.取文档(网址,False)['index']['plugins']:
            if 候选['name']==名称:
                插件=候选
                break
        if 插件 is None:
            return None
        return 自身.标注器()(插件)

    def 读条目详情(自身,网址:str,名称:str,版本:str,语言:str,选项:dict|None=None)->dict:
        '读一个已列出版本的详细介绍。其它注册表的 npm 版本只读条目仓库'
        if 选项 is None:
            选项={}
        语言们=自身.语言们(语言)
        文档=自身.取文档(网址,False)
        #在缓存文档里找该版本，没有就拒绝
        插件=None
        for 候选 in 文档['index']['plugins']:
            if 候选['name']==名称:
                插件=候选
                break
        列出=None
        if 插件 is not None:
            for 候选 in 插件['versions']:
                if 候选['version']==版本:
                    列出=候选
                    break
        if 插件 is None or 列出 is None:
            raise 插件市场错误(网址+' lists no '+名称+'@'+版本+' (plugin-market/unknown-plugin)')
        声明=插件.get('repository')
        找到=None if not isinstance(声明,dict) else 仓库于(声明.get('url') or '')
        仓库=None
        if 找到 is not None:
            目录=声明.get('directory') if isinstance(声明.get('directory'),str) else ''
            仓库=换字段(找到,目录=目录)
        #git 按提交取文件；仓库若就是来源目录就不再重复读
        来源=列出['source']
        if 来源['type']=='git':
            引用=仓库于(来源['url'])
            if 引用 is None:#索引不会给出这种网址
                return {'status':'none'}
            目录=来源.get('path') or ''
            if 仓库 is not None and 仓库.网址==引用.网址 and 仓库.目录==目录:
                仓库=None
            位置=详情位置(目录,仓库,仓库文件(引用,来源.get('commit'),自身.详情仓库选项()))
        #公共 npm 走 CDN；其它注册表没有可取的包文件，只读条目仓库
        elif 来源.get('registry') is None or 注册表主机(来源.get('registry')) in 公共注册表:
            仓库或清单=仓库 if 仓库 is not None else 'manifest'
            优先=选项.get('npmFileSources') or []
            位置=自身.npm位置(名称,版本,仓库或清单,优先)
        else:
            位置=详情位置('',仓库)
        return 自身.读详情(位置,语言们,选项.get('refresh') is True)

    def 语言们(自身,语言:str)->list:
        '显示语言及其前缀，最后是英文'
        try:
            return 语言链(语言)
        except Exception as 错误:
            raise 插件市场错误(错误消息(错误)+' (plugin-market/invalid-query: language format)')

    def 详情仓库选项(自身)->仓库读取选项:
        '单文件接口和克隆回退'
        return 仓库读取选项(
            自身.配置['fetchTimeoutMs'],
            自身.寿命,
            [主机.lower() for 主机 in 自身.配置['detailGitlabHosts']],#小写后比较
            自身.仓库,
        )

    def npm位置(自身,名称:str,版本:str,仓库:object,优先:list)->详情位置:
        '公共 npm 版本。优先列出的 CDN 排前面，没配置的不请求'
        来源=npm文件来源顺序(自身.配置['detailNpmFileSources'],优先)
        文件源=npm文件(名称,版本,来源,{'timeoutMs':自身.配置['fetchTimeoutMs'],'lifetime':自身.寿命})
        return 详情位置('',仓库,文件源)

    def 读详情(自身,位置:详情位置,语言们:list,刷新:bool)->dict:
        '详情失败收成本包错误，其它失败原样抛'
        try:
            return 自身.详情.读取(位置,语言们,刷新)
        except 详情失败 as 错误:
            raise 插件市场错误(错误消息(错误)+' (plugin-market/detail-unavailable: '+详情失败码(错误)+')')

    def 提供详情文件(自身,请求:object)->dict:
        'GET 详情文档旁的一张图片'
        网址=请求['url'] if isinstance(请求,dict) else getattr(请求,'url','')
        参数=urllib.parse.parse_qs(urllib.parse.urlparse(网址).query,keep_blank_values=True)
        文档表=参数.get('document') or []
        路径表=参数.get('path') or []
        文档=文档表[0] if len(文档表)>0 else None
        路径=路径表[0] if len(路径表)>0 else None
        缓存=f'private, max-age={int(自身.配置["cacheTtlMs"]//1000)}'
        if 文档 is None or 路径 is None:
            return 详情文件响应('invalid',缓存)
        try:
            return 详情文件响应(自身.详情.图片(文档,路径),缓存)
        except 详情失败 as 错误:
            return 详情文件响应(详情失败码(错误),缓存)

    def 取文档(自身,网址:str,刷新:bool,获取时刻:object=None)->dict:
        '可用缓存，或共用一次获取。带上先前的 fetchedAt 时，过期文档仍可回答后续页'
        来源=None
        for 候选 in 自身.来源():
            if 候选['url']==网址:
                来源=候选
                break
        if 来源 is None:
            raise 插件市场错误('不是已配置的索引来源：'+网址+' (plugin-market/unknown-index)')
        if 'error' in 来源:
            raise 插件市场错误(来源['error']+' (plugin-market/invalid-index-url: configured)')
        缓存=自身.缓存.get(网址)
        现在=当前毫秒()
        可用=缓存 is not None and (缓存['expiresAt']>现在 or (获取时刻 is not None and 缓存['document']['fetchedAt']==获取时刻))
        if not 刷新 and 可用:
            return 缓存['document']
        return 自身.共享获取(网址)

    def 标注器(自身)->可调用:
        '按现在的组合包和版本豁免标注'
        组合包表=自身.ctx.pluginManager.列出组合包()
        豁免体=自身.ctx.pluginManager.列出版本豁免()
        豁免=豁免体['exemptions']
        运行时版本=获取dsh运行时版本()

        def 标注(插件:dict)->dict:
            '一个插件'
            return 条目于(插件,组合包表,豁免,运行时版本)

        return 标注

    def 来源(自身)->list:
        '按写下的顺序。不可用的源带上拒绝原因，重复网址只留一次'
        见过=set()
        结果=[]
        for 网址 in 读取易失(自身.配置['indexes']):
            if 网址 in 见过:
                continue
            见过.add(网址)
            try:
                规范=规范化索引网址(网址)
            except Exception as 错误:
                结果.append({'url':网址,'error':错误消息(错误)})
                continue
            if 规范==网址:
                结果.append({'url':网址})
            else:
                结果.append({'url':网址,'error':'索引 URL 不是规范形式；请使用 '+规范})
        return 结果

    def 已配置(自身,网址:str)->bool:
        '获取完成时网址是否仍是可用源'
        for 来源 in 自身.来源():
            if 来源['url']==网址 and 'error' not in 来源:
                return True
        return False

    def 共享获取(自身,网址:str)->dict:
        '同一网址只获取一次'
        #锁内登记；已有进行中的就等那一次的文档或错误
        with 自身.表锁:
            进行=自身.进行中.get(网址)
            if 进行 is None:
                进行=进行槽(threading.Event(),{})
                自身.进行中[网址]=进行
                负责=True
            else:
                负责=False
        if not 负责:
            进行.事件.wait()
            if '错误' in 进行.盒子:
                raise 进行.盒子['错误']
            return 进行.盒子['文档']
        try:
            #取到索引后，网址仍配置着才写入缓存
            索引=自身.获取索引(网址)
            先前=自身.缓存.get(网址)
            先前时刻=0 if 先前 is None else 先前['document']['fetchedAt']
            获取时刻=max(当前毫秒(),先前时刻+1)#同一毫秒也要不同
            文档={'index':索引,'fetchedAt':获取时刻,'search':市场搜索(索引)}
            if 自身.已配置(网址):
                自身.缓存[网址]={'document':文档,'expiresAt':当前毫秒()+自身.配置['cacheTtlMs']}
                自身.错误.pop(网址,None)
            进行.盒子['文档']=文档
            return 文档
        except Exception as 错误:
            #失败同样只在仍配置时记下，再交给等待者
            if 自身.已配置(网址):
                自身.错误[网址]=错误消息(错误)#给 listIndexes
            进行.盒子['错误']=错误
            raise
        finally:
            进行.事件.set()
            with 自身.表锁:
                if 自身.进行中.get(网址) is 进行:
                    del 自身.进行中[网址]

    def 获取索引(自身,网址:str)->dict:
        '拒绝重定向，正文超过 maxBytes 立即停'
        def 失败(理由:str)->插件市场错误:
            '带上网址和理由'
            return 插件市场错误('Could not fetch '+网址+': '+理由+' (plugin-market/fetch-failed)')

        请求=urllib.request.Request(网址,headers={'accept':'application/json'},method='GET')#只要 JSON
        开启器=urllib.request.build_opener(拒绝重定向)
        try:
            响应=开启器.open(请求,timeout=自身.配置['fetchTimeoutMs']/1000.0)
        except urllib.error.HTTPError as 错误:
            raise 失败(f'HTTP {错误.code}')
        except Exception as 错误:
            raise 失败(原因链(错误))
        try:
            if not (200<=响应.status<=299):
                raise 失败(f'HTTP {响应.status}')
            字节=自身.读正文(响应,失败)
        finally:
            响应.close()
        try:
            结果=在线程解析索引(字节,网址)
        except Exception as 错误:
            raise 失败(错误消息(错误))
        if 结果['ok']:
            return 结果['index']
        raise 插件市场错误(网址+': '+结果['message']+' (plugin-market/invalid-index: '+结果['reason']+')')

    def 读正文(自身,响应:object,失败:可调用)->bytes:
        '读完全部正文。一超过 maxBytes 就拒绝'
        上限=自身.配置['maxBytes']
        过大=f'正文超过 {上限} 字节'
        长度文本=响应.headers.get('Content-Length')
        if isinstance(长度文本,str) and 长度文本.isdigit() and int(长度文本)>上限:
            raise 失败(过大)
        块表=[]
        大小=0
        try:
            while True:
                正文档=响应.read(65536)
                if not 正文档:
                    break
                大小+=len(正文档)
                if 大小>上限:
                    raise 失败(过大)
                块表.append(正文档)
        except 插件市场错误:#已经是获取失败，不再包一层
            raise
        except Exception as 错误:
            raise 失败(错误消息(错误))
        return b''.join(块表)

default=插件市场#Cordis 默认导出
