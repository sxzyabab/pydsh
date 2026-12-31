'插件详情文档的只读文件来源：本地包目录，以及公共文件 CDN 上已发布的 npm 版本。来源在调用之间不保留状态'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os,stat
lazy import re#模块层编译一次
lazy import urllib.error
lazy import urllib.request
lazy from urllib.parse import quote,urljoin,urlparse
lazy from typing import Literal,TypedDict

__all__=[
    '详情失败','详情过大','详情网络','详情拒绝','详情无git','详情无效','详情失败工具',
    '找到的文件','详情文件','自述文件名表','详情路径工具','本地文件',
    '远程文件选项','获取到正文成功','获取到正文失败','获取到正文','详情请求工具','npm文件来源','npm文件工具',
]

#列不出目录时靠这个模式认 README、README.md、README.markdown，大小写不限
自述模式=re.compile(r'^readme(?:\.md|\.markdown)?\Z',re.ASCII|re.IGNORECASE)
最大重定向=3

class 不处理状态(urllib.request.HTTPErrorProcessor):
    '把任意状态码的响应原样交回，不跟随、不抛'
    def http_response(自身,请求对象:object,响应:object)->object:
        return 响应
    https_response=http_response#urllib 对 https 调的是这个名字

不跟随=urllib.request.build_opener(不处理状态)

class 详情失败(Exception):
    '不得回退的读取。子类是调用方的不同处置，码在 HTTP 出口才出现'
    def __init__(自身,消息:str):
        '消息写明这一次为什么读不成'
        super().__init__(消息)
        自身.name='DetailFailure'

class 详情过大(详情失败):
    '结果超过上限。ttl 内再读仍会失败'

class 详情网络(详情失败):
    '传输失败。可以换下一个来源或稍后重试'

class 详情拒绝(详情失败):
    '来源拒绝了凭据。ttl 内再读仍会失败'

class 详情无git(详情失败):
    '需要 Git 但运行不了'

class 详情无效(详情失败,ValueError):
    '路径或文件声明不对。改声明才能过'

_详情码表=(
    (详情过大,'too-large'),
    (详情网络,'network'),
    (详情拒绝,'denied'),
    (详情无git,'git-unavailable'),
    (详情无效,'invalid'),
)

class 详情失败工具:
    '把详情失败对象收成 HTTP 用的稳定码'

    @staticmethod
    def 详情失败码(错误:object)->str:
        'HTTP 正文和状态用的稳定码。没登记的种类当场 KeyError'
        for 类型,码 in _详情码表:
            if isinstance(错误,类型):
                return 码
        raise KeyError('没有登记详情失败种类：'+type(错误).__name__)

class 找到的文件(TypedDict):
    '按名称找到的一个文件'
    path:str#相对源根、以 / 分隔的路径
    bytes:bytes

class 详情文件:
    '一个根下的文件。相对路径以 / 分隔，不以 / 开头，不含 . 或 .. 段'
    def __init__(自身,键:str,读取:可调用,自述:可调用):
        '记下内容身份与读取函数。相同键的两个来源读到相同字节'
        自身.键=键
        自身.读取实现=读取
        自身.自述实现=自述

    def 读取(自身,路径:str,最大字节:int,信号:object)->bytes|None:
        '读一个普通文件。不存在时没有返回；来源失败或超过最大字节时抛详情失败'
        return 自身.读取实现(路径,最大字节,信号)

    def 读自述(自身,目录:str,最大字节:int,信号:object)->dict|None:
        '读目录的 README。没有时没有返回；来源失败或超过最大字节时抛详情失败'
        return 自身.自述实现(目录,最大字节,信号)

自述文件名表=('README.md','readme.md','Readme.md','README.markdown','README')

class 详情路径工具:
    '详情文件相对根的路径拼接，以及按名称挑选 README'

    @staticmethod
    def 拼接路径(目录:str,名称:str)->str:
        '把目录和文件名拼成相对根的路径。目录为空表示根'
        if 目录=='':
            return 名称
        return 目录+'/'+名称

    @staticmethod
    def 自述文件名(名称表:list)->str|None:
        '按自述文件名表的顺序，再按名称，从目录项里挑 README'
        候选=[]
        for 名称 in 名称表:
            if 自述模式.search(名称) is not None:
                候选.append(名称)
        def 自述排序键(名称:str)->tuple:
            '先按名单顺序，再按名称'
            if 名称 in 自述文件名表:
                等级=自述文件名表.index(名称)
            else:
                等级=len(自述文件名表)
            return (等级,名称)
        候选.sort(key=自述排序键)
        if len(候选)==0:
            return None
        return 候选[0]

    @staticmethod
    def 按名读自述(读取:可调用,目录:str,最大字节:int,信号:object,名称表:tuple|list|None=None)->dict|None:
        '读名称表里第一个存在的 README。读取抛出的详情失败原样抛出'
        if 名称表 is None:
            名称表=自述文件名表
        for 名称 in 名称表:
            路径=详情路径工具.拼接路径(目录,名称)
            字节=读取(路径,最大字节,信号)
            if 字节 is not None:
                return {'path':路径,'bytes':字节}
        return None

class 详情请求工具:
    '远程详情文件的超限、源判定与 GET 正文读取'

    @staticmethod
    def 过大(标签:str,最大字节:int)->详情过大:
        '超过字节上限。种类 too-large 原样，诊断给调用方'
        return 详情过大(f'{标签}超过{最大字节}字节')

    @staticmethod
    def 错误文本(错误:object)->str:
        '失败对象在拼进诊断之前收成文本'
        return str(错误)

    @staticmethod
    def 获取源(文本:str)->str:
        'http(s) 的源；其他方案是 null'
        部分=urlparse(文本)
        方案=部分.scheme.lower()
        if 方案 not in ('http','https'):
            return 'null'
        try:
            主机=部分.hostname
        except ValueError:
            return 'null'
        if not 主机:
            return 'null'
        主机=主机.lower()
        try:
            端口=部分.port
        except ValueError:
            return 'null'
        if 端口 is not None and not ((方案=='http' and 端口==80) or (方案=='https' and 端口==443)):
            return 方案+'://'+主机+':'+str(端口)
        return 方案+'://'+主机

    @staticmethod
    def 请求正文(网址:str,最大字节:int,信号:object,选项:远程文件选项)->获取到正文:
        """GET 一个网址，只跟随同一源内的重定向，正文不超过最大字节。
        没有响应或正文失败是 network；超过最大字节是 too-large。
        套接字超时对应该次读取的截止"""
        超时秒=选项['timeoutMs']/1000
        目标=网址
        响应=None
        跳=0
        #没有 Location、跨出最初的源，或已经跟满最大重定向，就停在当前响应
        while True:
            请求=urllib.request.Request(目标,method='GET')
            try:
                响应=不跟随.open(请求,timeout=超时秒)
            except Exception as 错误:
                raise 详情网络(f'无法请求 {目标}: {详情请求工具.错误文本(错误)}') from 错误
            位置=响应.headers.get('Location') if 300<=响应.status<400 else None
            绝对=urljoin(目标,位置) if 位置 is not None else ''
            if 位置 is None:
                能解析=False
            else:
                try:
                    绝对位置=urljoin(目标,位置)
                except ValueError:
                    能解析=False
                else:
                    部分=urlparse(绝对位置)
                    if 部分.scheme=='':
                        能解析=False
                    elif 部分.scheme.lower() in ('http','https'):
                        try:
                            主机=部分.hostname
                        except ValueError:
                            能解析=False
                        else:
                            能解析=bool(主机)
                    else:
                        能解析=True
            if 位置 is None or not 能解析 or 详情请求工具.获取源(绝对)!=详情请求工具.获取源(网址) or 跳==最大重定向:
                break
            响应.close()
            目标=绝对
            跳+=1
        答案=响应
        if not (200<=答案.status<300):
            状态=答案.status
            答案.close()
            return {'ok':False,'status':状态}
        声明=答案.headers.get('Content-Length')
        try:
            长度=int(声明) if 声明 else 0
        except ValueError:
            #声明的长度不是整数时继续读，不把坏头当成超限
            长度=0
        if 长度>最大字节:
            答案.close()
            raise 详情请求工具.过大(网址,最大字节)

        #正文按 8KiB 一块读，累计超过最大字节就停
        块组=[]
        大小=0
        try:
            while True:
                块=答案.read(8192)
                if not 块:
                    break
                大小+=len(块)
                if 大小>最大字节:
                    raise 详情请求工具.过大(网址,最大字节)
                块组.append(块)
        except 详情失败:
            raise
        except Exception as 错误:
            raise 详情网络(f'无法读取 {网址}: {详情请求工具.错误文本(错误)}') from 错误
        finally:
            答案.close()
        return {'ok':True,'bytes':b''.join(块组)}

def 本地文件(根:str,修订:str)->详情文件:
    '本地包目录里的文件。真实位置离开该目录的路径按不存在读。修订进内容键，重装后视为另一份文件'
    键='local:'+根+'@'+修订

    def 读取(路径:str,最大字节:int,信号:object=None)->bytes|None:
        '读一个普通文件；离开目录、缺失或不可读时没有返回'
        try:
            if not os.path.exists(根):
                return None
            基=os.path.realpath(根)
            拼接=os.path.join(基,*路径.split('/'))
            if not os.path.exists(拼接):
                return None
            文件=os.path.realpath(拼接)
            内部=os.path.relpath(文件,基)
            if 内部=='.' or 内部=='..' or 内部.startswith('..'+os.sep) or os.path.isabs(内部):
                return None
            信息=os.lstat(文件)
            if not stat.S_ISREG(信息.st_mode):
                return None
            if 信息.st_size>最大字节:
                raise 详情请求工具.过大(路径,最大字节)
        #详情失败是超限，要原样抛；权限、断链和 Windows 跨盘相对路径按没有文件
        except 详情失败:
            raise
        except (OSError,ValueError):
            return None
        with open(文件,'rb') as 句柄:
            字节=句柄.read()
        if len(字节)>最大字节:
            raise 详情请求工具.过大(路径,最大字节)
        return 字节

    def 读自述(目录:str,最大字节:int,信号:object)->dict|None:
        '列出目录里的普通文件和符号链接，再按名称读 README'
        try:
            分段=[] if 目录=='' else 目录.split('/')
            列表目录=根 if len(分段)==0 else os.path.join(根,*分段)
            名称表=[]
            with os.scandir(列表目录) as 扫描:
                for 条目 in 扫描:
                    if 条目.is_file(follow_symlinks=False) or 条目.is_symlink():
                        名称表.append(条目.name)
        except OSError:
            return None
        名称=详情路径工具.自述文件名(名称表)
        if 名称 is None:
            return None
        路径=详情路径工具.拼接路径(目录,名称)
        字节=读取(路径,最大字节,信号)
        if 字节 is None:
            return None
        return {'path':路径,'bytes':字节}

    return 详情文件(键,读取,读自述)

class 远程文件选项(TypedDict):
    '远程文件来源的请求设置'
    timeoutMs:int#单次读取的截止毫秒
    lifetime:object#比单次读取更长的寿命信号，带 is_set 与原因

class 获取到正文成功(TypedDict):
    '2xx 响应的正文'
    ok:Literal[True]
    bytes:bytes

class 获取到正文失败(TypedDict):
    '非 2xx 的状态，含转到其他源的重定向'
    ok:Literal[False]
    status:int

获取到正文=获取到正文成功|获取到正文失败

npm文件来源=('jsdelivr','unpkg','npmmirror')

class npm文件工具:
    '已发布 npm 版本在公共文件 CDN 上的来源顺序、路径编码与只读文件来源'

    @staticmethod
    def npm文件来源顺序(已配置:list,优先:list|None=None)->list:
        '已配置且被偏好的 CDN 按偏好顺序在前，然后是其余已配置的 CDN。没配置的偏好不会被询问'
        if 优先 is None:
            优先=()
        靠前=[]
        for 来源 in 已配置:
            if 来源 in 优先:
                靠前.append(来源)
        def 优先键(来源:object)->int:
            return 优先.index(来源)
        靠前.sort(key=优先键)
        其余=[]
        for 来源 in 已配置:
            if 来源 not in 靠前:
                其余.append(来源)
        return 靠前+其余

    @staticmethod
    def 编码路径(路径:str)->str:
        '把以 / 分隔的路径逐段做百分号编码'
        段表=[]
        for 段 in 路径.split('/'):
            段表.append(quote(段,safe="-_.!~*'()"))#与 encodeURIComponent 同一组不编码字符
        return '/'.join(段表)

    @staticmethod
    def npm文件(名称:str,版本:str,来源表:list,选项:远程文件选项)->详情文件:
        '按给定顺序从公共文件 CDN 读一个已发布版本。404 表示包里没有该文件；网络失败或其他状态再问下一个'
        键='npm:'+名称+'@'+版本
        def jsdelivr网址(路径:str)->str:
            'jsDelivr 上该文件的网址'
            return 'https://cdn.jsdelivr.net/npm/'+名称+'@'+版本+'/'+npm文件工具.编码路径(路径)
        def unpkg网址(路径:str)->str:
            'unpkg 上该文件的网址'
            return 'https://unpkg.com/'+名称+'@'+版本+'/'+npm文件工具.编码路径(路径)
        def npmmirror网址(路径:str)->str:
            'npmmirror 上该文件的网址'
            return 'https://registry.npmmirror.com/'+名称+'/'+版本+'/files/'+npm文件工具.编码路径(路径)
        npm网址=frozendict({
            'jsdelivr':jsdelivr网址,
            'unpkg':unpkg网址,
            'npmmirror':npmmirror网址,
        })

        def 读取(路径:str,最大字节:int,信号:object)->bytes|None:
            '404 表示包里没有该文件；网络失败或其他状态再问下一个 CDN'
            失败列表=[]
            for 来源 in 来源表:
                网址=npm网址[来源](路径)
                try:
                    正文=详情请求工具.请求正文(网址,最大字节,信号,选项)
                except 详情失败 as 错误:
                    if not isinstance(错误,详情网络):
                        raise
                    失败列表.append(str(错误))
                    continue
                if 正文['ok']:
                    return 正文['bytes']
                if 正文['status']==404:
                    return None
                失败列表.append(网址+': HTTP '+str(正文['status']))
            raise 详情网络('; '.join(失败列表))

        def 读自述(目录:str,最大字节:int,信号:object)->dict|None:
            '不能列目录时按固定名称试 README'
            return 详情路径工具.按名读自述(读取,目录,最大字节,信号)

        return 详情文件(键,读取,读自述)
