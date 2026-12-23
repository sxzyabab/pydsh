'需要凭据或没有匿名单文件接口的仓库，用深度 1、不含文件内容的裸克隆'
from __future__ import annotations
from collections.abc import Callable as 可调用
import os,re,time,hashlib,shutil,tempfile,subprocess,threading
from dataclasses import dataclass as 数据类
import urllib.request,urllib.error
from ....工具.原子写入 import 写锁工具
from ....工具.插件详情 import 详情网络,详情拒绝,详情无git,详情过大,自述文件名
from ....基础设施.通用工具 import 当前毫秒
from ....子进程.子进程 import 擦洗父环境#去掉凭证形态和 DSH_
from ..异常 import 文件过大#超限文件不删克隆

__all__=['仓库缓存']

操作命令数=4#一次操作最多这么条会联系远端的 Git 命令
暂存前缀='.init-'#初始化中的目录；更旧的是被停掉的进程留下的
网络失败=re.compile('Could not resolve host|Failed to connect|Connection (?:refused|reset)|timed out|Network is unreachable|SSL|TLS',re.IGNORECASE)#连接失败或超时，不是服务器拒绝

def 目录大小(路径:str)->int:
    '目录里普通文件的字节合计'
    合计=0
    for 当前,目录名表,文件名表 in os.walk(路径):
        for 文件名 in 文件名表:
            文件路径=os.path.join(当前,文件名)
            try:#可能正被删
                合计+=os.path.getsize(文件路径)
            except FileNotFoundError:#测量途中被删掉
                continue
    return 合计

def 删除树(路径:str):
    '删掉目录。已经不存在则什么也不做'
    if os.path.lexists(路径):
        shutil.rmtree(路径)

def git环境()->dict:
    '每条 Git 命令的环境：擦洗后的父环境，去掉 GIT_ 覆盖，不提示、不下载 LFS'
    环境={}
    for 名,值 in 擦洗父环境().items():
        if 名.startswith('GIT_') and 名!='GIT_SSH' and 名!='GIT_SSH_COMMAND':#钩子留下的覆盖
            continue
        环境[名]=值
    if 'GIT_SSH' not in 环境 and 'GIT_SSH_COMMAND' not in 环境:#用户没指定 ssh
        环境['GIT_SSH_COMMAND']='ssh -o BatchMode=yes'#不交互
    环境.update({
        'LC_ALL':'C',#网络失败靠英文诊断匹配，判断仍看退出与诊断文本
        'GIT_TERMINAL_PROMPT':'0',#不提示
        'GIT_ASKPASS':'',#不弹窗
        'SSH_ASKPASS':'',#不弹窗
        'SSH_ASKPASS_REQUIRE':'never',
        'GCM_INTERACTIVE':'never',#凭据管理器不交互
        'GIT_LFS_SKIP_SMUDGE':'1',#不下载 LFS
        'GIT_LITERAL_PATHSPECS':'1',#路径按字面
    })
    return 环境

def 远端失败(结果:dict,标签:str)->Exception:
    '联系远端的 Git 失败：超时或连接失败是 network，其余是 denied'
    种类=详情网络 if 网络失败.search(结果['diagnostic']) is not None else 详情拒绝
    return 种类(标签+': '+结果['diagnostic'])

@数据类(frozen=True)
class 克隆选项:
    '一个详情仓库缓存的目录、上限、时限和允许的传输'
    目录:object
    单库上限:object
    缓存上限:object
    超时毫秒:object
    存活毫秒:object
    传输:object

@数据类(frozen=True)
class 进行槽:
    '同一次探测的等待事件，和交给等待者的结果盒子'
    事件:object
    盒子:dict

class 仓库缓存:
    '一个服务拥有的详情仓库部分克隆'
    def __init__(自身,选项:克隆选项):
        '记下目录、上限、时限和传输'
        自身.目录=选项.目录
        自身.单库上限=选项.单库上限
        自身.缓存上限=选项.缓存上限
        自身.超时毫秒=选项.超时毫秒
        自身.存活毫秒=选项.存活毫秒
        自身.传输=list(选项.传输)
        自身.表锁=threading.Lock()
        自身.目录锁={}
        自身.头={}
        自身.git能启动=False
        自身.可见={}
        自身.检查中={}
        自身.运行中=set()

    def 是否公开(自身,网址:str)->bool:
        '智能 HTTP 端点是否不带凭据就回答。2xx 为真；401、403、404 和重定向为假'
        现在=当前毫秒()
        缓存=自身.可见.get(网址)
        if 缓存 is not None and 缓存['expiresAt']>现在:
            return 缓存['value']
        with 自身.表锁:
            进行=自身.检查中.get(网址)
            if 进行 is None:
                进行=进行槽(threading.Event(),{})
                自身.检查中[网址]=进行
                负责=True
            else:
                负责=False
        if not 负责:
            进行.事件.wait()
            if '错误' in 进行.盒子:
                raise 进行.盒子['错误']
            return 进行.盒子['值']
        try:
            公开=自身.探测(网址)
            进行.盒子['值']=公开
            return 公开
        except Exception as 错误:
            进行.盒子['错误']=错误
            raise
        finally:
            进行.事件.set()
            with 自身.表锁:
                if 自身.检查中.get(网址) is 进行:
                    del 自身.检查中[网址]

    def 探测(自身,网址:str)->bool:
        '不带用户配置、凭据助手和 netrc，问 info/refs'
        端点=网址+'/info/refs?service=git-upload-pack'#智能 HTTP
        请求=构造请求(端点)
        try:
            响应=不跟随打开(请求,自身.超时毫秒/1000)#不跟随重定向
        except Exception as 错误:
            raise 详情网络(f'无法连接 {端点}: {错误}')
        try:
            状态=响应.status if getattr(响应,'status',None) is not None else 响应.code
            成功=200<=状态<=299
        finally:
            响应.close()#不读正文
        if not 成功 and 状态 not in (401,403,404) and not (300<=状态<=399):
            raise 详情网络(f'{端点} 返回 HTTP {状态}')
        自身.可见[网址]={'value':成功,'expiresAt':当前毫秒()+自身.存活毫秒}
        return 成功

    def 读取(自身,网址:str,提交:str|None,路径:str,最大字节:object)->object:
        '读仓库里的一个普通文件。提交缺省为默认分支。没有该文件则返回 None'
        def 操作(仓库:str)->object:
            '在锁里读'
            提交标识=自身.提交(仓库,网址,提交)
            文件表=自身.文件表(仓库,提交标识,路径)
            对象=文件表.get(路径)
            if 对象 is None:
                return None
            return 自身.对象(仓库,网址,对象,路径,最大字节)
        return 自身.加锁(网址,操作)

    def 读自述(自身,网址:str,提交:str|None,目录:str,最大字节:object)->object:
        '读目录里的 README.md、README.markdown 或 README，大小写不限'
        def 操作(仓库:str)->object:
            '在锁里读'
            提交标识=自身.提交(仓库,网址,提交)
            前缀='' if 目录=='' else 目录+'/'
            列举=None if 目录=='' else 前缀
            文件表=自身.文件表(仓库,提交标识,列举)
            名字=自述文件名([路径[len(前缀):] for 路径 in 文件表 if 路径.startswith(前缀)])
            if 名字 is None:
                return None
            路径=前缀+名字
            return {'path':路径,'bytes':自身.对象(仓库,网址,文件表[路径],路径,最大字节)}
        return 自身.加锁(网址,操作)

    def 等结束(自身):
        '等到每条还在跑的 Git 命令结束'
        for 事件 in list(自身.运行中):
            事件.wait()

    def 取目录锁(自身,仓库:str)->object:
        '同一仓库目录的进程内锁'
        with 自身.表锁:
            锁=自身.目录锁.get(仓库)
            if 锁 is None:
                锁=threading.Lock()
                自身.目录锁[仓库]=锁
            return 锁

    def 加锁(自身,网址:str,操作:可调用)->object:
        '同一仓库串行。除文件超过本次读取上限外，失败或取消都删掉克隆'
        仓库=os.path.join(自身.目录,hashlib.sha256(网址.encode('utf-8')).hexdigest()[:24])#按网址摘要命名

        def 跑()->object:
            '操作失败则删仓库'
            try:
                return 操作(仓库)
            except 文件过大:#文件超限，克隆仍可用
                raise
            except Exception:#其它失败或取消时删掉损坏的克隆
                删除树(仓库)
                raise

        return 自身.串行(仓库,跑)

    def 串行(自身,仓库:str,操作:可调用)->object:
        '本进程和共用缓存目录的其它进程都排完后才跑'
        锁=自身.取目录锁(仓库)
        完成=threading.Event()
        自身.运行中.add(完成)
        锁.acquire()
        try:
            os.makedirs(自身.目录,exist_ok=True)
            等待毫秒=操作命令数*自身.超时毫秒#文件锁等待
            return 写锁工具.带文件锁(仓库,操作,{'waitMs':等待毫秒})
        finally:
            锁.release()
            完成.set()
            自身.运行中.discard(完成)

    def 提交(自身,仓库:str,网址:str,提交:str|None)->str:
        '要读的那一次修订。必要时下载该修订或默认分支'
        #先确认 git 能启动；没有克隆就在旁边初始化，失败则删掉半截
        if not 自身.git能启动:
            try:
                自身.运行(自身.目录,['--version'],1024)
            except Exception as 错误:
                raise 详情无git(str(错误))
            自身.git能启动=True
        if not os.path.exists(仓库):
            暂存=tempfile.mkdtemp(prefix=暂存前缀,dir=自身.目录)
            try:
                自身.运行(暂存,['init','--quiet','--bare','--template='])
                for 键,值 in (('remote.origin.url',网址),('remote.origin.promisor','true'),('remote.origin.partialclonefilter','blob:none')):
                    自身.运行(暂存,['config',键,值])
                os.rename(暂存,仓库)
            finally:
                if os.path.exists(暂存):
                    删除树(暂存)
        现在=time.time()
        os.utime(仓库,(现在,现在))
        #指定提交或未过期的默认分支，本地已有就不用再取
        已有缓存头=自身.头.get(网址)
        if 提交 is not None:
            候选提交=提交
        elif 已有缓存头 is not None and 已有缓存头['expiresAt']>当前毫秒():
            候选提交=已有缓存头['value']
        else:
            候选提交=None
        if 候选提交 is not None and not 自身.运行git(['show-ref','--verify','--quiet','refs/dsh/'+候选提交],仓库)['failed']:
            return 候选提交
        #取回后记在 refs/dsh，避免没有大小监视的惰性下载
        自身.取回(仓库,网址,提交 if 提交 is not None else 'HEAD')
        if 提交 is not None:
            取回提交标识=提交
        else:
            取回提交标识=自身.运行(仓库,['rev-parse','FETCH_HEAD']).decode('utf-8').strip()
        自身.运行(仓库,['update-ref','refs/dsh/'+取回提交标识,取回提交标识])
        if 提交 is None:
            自身.头[网址]={'value':取回提交标识,'expiresAt':当前毫秒()+自身.存活毫秒}
        return 取回提交标识

    def 取回(自身,仓库:str,网址:str,目标:str):
        '把目标修订下载到本地，不带文件内容，然后按总上限淘汰'
        参数=['fetch','--quiet','--depth','1','--filter=blob:none','--no-tags','origin',目标]
        结果=自身.监视(仓库,网址,参数,网址+': git fetch')
        if 结果['overflowed']:#输出超限时进程已经结束
            raise 详情过大(网址+': output exceeded limit')
        自身.淘汰(仓库)

    def 监视(自身,仓库:str,网址:str,参数:list,标签:str,最大缓冲:object=None)->dict:
        '可能下载对象的命令。命令结束后增长超过单库上限则失败，调用方的锁再删仓库'
        if 最大缓冲 is None:
            最大缓冲=自身.单库上限
        之前=目录大小(仓库)#命令前
        结果=自身.运行git(参数,仓库,最大缓冲)
        if (not 结果['failed'] and 目录大小(仓库)-之前>自身.单库上限):
            raise 详情过大(f'{网址}：一次获取增加超过 {自身.单库上限} 字节')
        if 结果['failed'] and not 结果['overflowed']:
            raise 远端失败(结果,标签)
        return 结果

    def 淘汰(自身,保留:str):
        '删到总量以内。正在用的仓库最后删，而且只排队不等待'
        条目表=[]
        try:
            名字表=os.listdir(自身.目录)
        except FileNotFoundError:
            return
        for 名字 in 名字表:
            路径=os.path.join(自身.目录,名字)
            try:
                状态=os.stat(路径)
            except FileNotFoundError:
                continue
            if 名字.startswith(暂存前缀):#暂存还可能有 Git 在用
                continue
            elif os.path.isdir(路径):
                条目表.append({'path':路径,'size':目录大小(路径),'used':状态.st_mtime})
        合计=sum(条目['size'] for 条目 in 条目表)

        def 排序键(条目:dict)->tuple:
            '正在用的放最后，其余按最近使用从旧到新'
            return (1 if 条目['path']==保留 else 0,条目['used'])

        for 条目 in sorted(条目表,key=排序键):
            if 合计<=自身.缓存上限:
                return
            自身.后台删除(条目['path'])
            合计-=条目['size']#先按测量值减，删除在后面

    def 后台删除(自身,路径:str):
        '不等待的删除。调用方可能正持有另一仓库的锁'
        def 跑():
            '串行删'
            def 删除():
                '强制递归删。删不掉就留到下次再量'
                try:
                    删除树(路径)
                except OSError:
                    return
            自身.串行(路径,删除)
        threading.Thread(target=跑, daemon=True).start()#不等，避免和另一仓库的锁交叉等待

    def 文件表(自身,仓库:str,提交:str,路径:str|None)->dict:
        '树路径下的直接普通文件，或该路径上的文件，带 blob 标识。列树不下载文件内容'
        参数=['ls-tree','-z',提交]
        if 路径 is not None:
            参数.extend(['--',路径])
        列表=自身.运行(仓库,参数).decode('utf-8')
        文件={}
        for 行 in 列表.split('\0'):
            匹配=re.match(r'^100(?:644|755) blob ([0-9a-f]+)\t(.+)$',行)#普通文件；链接、子模块和树不是
            if 匹配 is not None:
                文件[匹配.group(2)]=匹配.group(1)
        return 文件

    def 对象(自身,仓库:str,网址:str,对象标识:str,路径:str,最大字节:object)->bytes:
        '读 blob。克隆里还没有内容时在仓库大小上限内下载'
        结果=自身.监视(仓库,网址,['cat-file','blob',对象标识],'git cat-file '+路径,最大字节)
        if 结果['overflowed']:
            raise 文件过大(路径,最大字节)#不删克隆
        自身.淘汰(仓库)#下载后也卡总量
        return 结果['stdout']

    def 运行(自身,仓库:str,参数:list,最大缓冲:object=None)->bytes:
        '跑一条只碰本地对象的 Git。失败是普通错误，不表示仓库拒绝'
        结果=自身.运行git(参数,仓库,最大缓冲)
        if 结果['failed'] or 结果['overflowed']:#失败或输出超限时进程已经结束
            首段=参数[0] if len(参数)>0 else ''
            raise RuntimeError('git '+首段+': '+结果['diagnostic'])#不缓存成拒绝
        return 结果['stdout']

    def 运行git(自身,参数:list,工作目录:str,最大缓冲:object=None)->dict:
        '禁止仓库自带程序，并且只允许配置的传输'
        if 最大缓冲 is None:
            最大缓冲=自身.单库上限
        #拼好 -c：关掉仓库程序，再按配置放开传输
        安全=[]
        设置表=[
            'core.askPass=','core.hooksPath='+os.devnull,'core.fsmonitor=false','submodule.recurse=false',
            'gc.auto=0','maintenance.auto=false','protocol.allow=never',
        ]
        for 传输 in 自身.传输:
            设置表.append('protocol.'+传输+'.allow=always')
        for 设置 in 设置表:
            安全.extend(['-c',设置])
        try:
            进程=subprocess.Popen(
                ['git',*安全,*参数],
                cwd=工作目录,
                env=git环境(),#不继承未擦洗的父环境
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,#保留末尾换行
                stderr=subprocess.PIPE,
            )
        except FileNotFoundError as 错误:#没有 git
            return {'stdout':b'','failed':True,'overflowed':False,'diagnostic':str(错误)}
        输出=bytearray()
        错误输出=bytearray()
        溢出={'是':False}
        错误超了={'是':False}
        输出完=threading.Event()
        错误完=threading.Event()

        def 读输出():
            '一直读到 Git 自己关掉管道。超过上限只标记，继续把管道读完'
            while True:
                输出块=进程.stdout.read(65536)
                if not 输出块:
                    break
                if not 溢出['是']:
                    输出.extend(输出块)
                    if len(输出)>最大缓冲:
                        溢出['是']=True
                        del 输出[最大缓冲:]
            输出完.set()

        def 读错误():
            '一直读到 Git 自己关掉管道。超过上限只标记，继续把管道读完'
            while True:
                错误块=进程.stderr.read(65536)
                if not 错误块:
                    break
                if not 错误超了['是']:
                    错误输出.extend(错误块)
                    if len(错误输出)>自身.单库上限:
                        错误超了['是']=True
                        del 错误输出[自身.单库上限:]
            错误完.set()

        #两路都读到管道关闭；超限只标记，不提前杀进程
        threading.Thread(target=读输出,daemon=True).start()
        threading.Thread(target=读错误,daemon=True).start()
        开始=time.monotonic()
        进程.wait()
        输出完.wait()
        错误完.wait()
        #进程结束后才用经过的时间判定超时，并合成诊断
        超时了=(time.monotonic()-开始)*1000>=自身.超时毫秒
        返回码=进程.returncode
        片段=[]
        if 超时了:
            片段.append('timed out')
        if 错误超了['是']:
            片段.append('标准错误超出上限')
        if 溢出['是']:
            片段.append('标准输出超出上限')
        if 返回码!=0:
            片段.append(f'命令失败，退出码 {返回码}')
        简述='\n'.join(片段)
        错误文本=bytes(错误输出).decode('utf-8','replace').strip()
        诊断=(简述+'\n'+错误文本).strip()
        return {
            'stdout':bytes(输出),
            'failed':返回码!=0 or 超时了 or 错误超了['是'] or 溢出['是'],
            'overflowed':溢出['是'],
            'diagnostic':诊断,
        }

class 重定向处理(urllib.request.HTTPRedirectHandler):
    '探测仓库时把 3xx 留在这一次响应里，不继续请求。索引获取则直接报错'
    def redirect_request(自身,请求对象:object,响应:object,状态码:object,消息:object,响应头:object,新网址:object):
        '不发出下一次请求'
        return None#让上层看见 3xx

def 构造请求(网址:str)->object:
    '不带凭据的 GET'
    return urllib.request.Request(网址,method='GET')

def 不跟随打开(请求:object,超时秒:float)->object:
    '3xx 作为响应交回'
    开启器=urllib.request.build_opener(重定向处理)
    try:
        return 开启器.open(请求,timeout=超时秒)
    except urllib.error.HTTPError as 错误:#含不跟随的 3xx
        return 错误
