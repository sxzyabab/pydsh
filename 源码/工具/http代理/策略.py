from __future__ import annotations
lazy import re
lazy from urllib.parse import urlparse as 解析网址
__all__=[
    '环回绕过代理','策略环境名','代理环境名','直连策略',
    '代理策略工具',
]

环回绕过代理=('localhost','127.0.0.1','::1','[::1]')
策略环境名={
    'http代理':['http_proxy','HTTP_PROXY'],
    'https代理':['https_proxy','HTTPS_PROXY'],
    '绕过代理':['no_proxy','NO_PROXY'],
}
代理环境名=tuple(
    [名称 for 名称列表 in 策略环境名.values() for 名称 in 名称列表]
    +['all_proxy','ALL_PROXY']
)
支持协议=frozenset(['http:','https:'])
袜子协议=frozenset(['socks:','socks4:','socks4a:','socks5:','socks5h:'])
直连策略={'绕过代理':'','来源':'none'}

class 环境候选:
    '环境里胜出的一个非空值，以及写出它的变量名'
    def __init__(自身,内容:str,名称:str):
        '内容已修剪。名称是实际命中的大小写'
        自身.内容=内容
        自身.名称=名称

class 代理槽:
    '一个协议槽。已拒绝和缺席不是一回事：拒绝就不能再回退到别的协议'
    def __init__(自身,种类:str,内容:str|None=None):
        '种类是缺席、已接受或已拒绝。只有已接受才有内容'
        自身.种类=种类
        自身.内容=内容

缺席槽=代理槽('缺席')

class 代理诊断:
    '一个被拒绝的候选。调用方决定是警告还是失败'
    def __init__(自身,种类:str,来源:str,消息:str):
        '种类是 socks 或 invalid。消息给操作者，不带凭据'
        自身.种类=种类
        自身.来源=来源
        自身.消息=消息

class 代理解析:
    '要安装的策略，以及走到它之前被拒绝的候选'
    def __init__(自身,策略:dict,诊断:list):
        '策略是可克隆的字典。诊断按考虑顺序'
        自身.策略=策略
        自身.诊断=诊断

class 主机端口:
    '绕过条目里的主机，以及它自己写了的端口'
    def __init__(自身,主机:str,端口:str|None=None):
        '没写端口时端口为 None。裸 IPv6 不能按冒号拆'
        自身.主机=主机
        自身.端口=端口

#127/8 按点分十进制认，主机名里出现 127 不算环回
八位组=r'(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])'
环回第四版地址模式=re.compile(r'^127\.'+八位组+r'\.'+八位组+r'\.'+八位组+r'\Z',re.ASCII)

class 代理策略工具:
    '从环境读代理候选、判定网址与主机，并按策略选出该次请求的代理'

    @staticmethod
    def 读取环境名(环境:object,小写名:str)->环境候选|None:
        '小写优先，大写兜底。空白视为没设，免得空的小写盖住有内容的大写'
        for 名称 in (小写名,小写名.upper()):
            条目=环境[名称]
            if 条目 is None:
                continue
            变量值=条目['value'].strip()
            if 变量值!='':
                return 环境候选(变量值,名称)
        return None

    @staticmethod
    def 接受代理网址(候选:环境候选|None,诊断列表:list)->代理槽:
        '缺席、已接受、已拒绝。拒绝会记一条诊断'
        if 候选 is None:
            return 缺席槽
        解析结果=解析网址(候选.内容)
        协议=(解析结果.scheme+':') if 解析结果.scheme else ''
        if 协议=='':
            诊断列表.append(代理诊断(
                'invalid',候选.名称,
                候选.名称+' is not a valid URL; connecting directly',
            ))
            return 代理槽('已拒绝')
        if 协议 in 袜子协议:
            诊断列表.append(代理诊断(
                'socks',候选.名称,
                候选.名称+' names a SOCKS proxy, which is not supported; connecting directly for that scheme — set an http:// or https:// proxy URL instead',
            ))
            return 代理槽('已拒绝')
        if 协议 not in 支持协议:
            诊断列表.append(代理诊断(
                'invalid',候选.名称,
                候选.名称+' uses the unsupported '+协议+'// scheme; connecting directly for that scheme — set an http:// or https:// proxy URL instead',
            ))
            return 代理槽('已拒绝')
        return 代理槽('已接受',候选.内容)

    @staticmethod
    def 解析协议槽(本槽:代理槽,*兜底代理列表:object)->str|None:
        '本槽被拒绝就直连。只有缺席才按顺序用兜底'
        if 本槽.种类=='已接受':
            return 本槽.内容
        if 本槽.种类=='已拒绝':
            return None
        for 兜底值 in 兜底代理列表:
            if 兜底值 is not None:
                return 兜底值
        return None

    @staticmethod
    def 解析代理策略(环境:object)->代理解析:
        '协议自己的变量优先，然后 ALL_PROXY。只有 HTTPS 才会再落到 HTTP 代理'
        诊断列表=[]
        全协议=代理策略工具.接受代理网址(代理策略工具.读取环境名(环境,'all_proxy'),诊断列表)
        全协议值=全协议.内容 if 全协议.种类=='已接受' else None
        环境http=代理策略工具.接受代理网址(代理策略工具.读取环境名(环境,'http_proxy'),诊断列表)
        环境https=代理策略工具.接受代理网址(代理策略工具.读取环境名(环境,'https_proxy'),诊断列表)
        http代理=代理策略工具.解析协议槽(环境http,全协议值)
        https代理=代理策略工具.解析协议槽(环境https,全协议值,http代理)
        if http代理 is None and https代理 is None:
            return 代理解析(dict(直连策略),诊断列表)
        绕过条目=代理策略工具.读取环境名(环境,'no_proxy')
        绕过代理=绕过条目.内容 if 绕过条目 is not None else None
        绕过条目列表=[条目.strip() for 条目 in re.split(r'[,\s]+',绕过代理 or '') if 条目.strip()!='']
        if '*' in 绕过条目列表:
            合并后='*'
        else:
            既有绕过小写=set(条目.lower() for 条目 in 绕过条目列表)
            追加=[条目 for 条目 in 环回绕过代理 if 条目.lower() not in 既有绕过小写]
            合并后=','.join(绕过条目列表+追加)
        策略={'绕过代理':合并后,'来源':'env'}
        if http代理 is not None:
            策略['http代理']=http代理
        if https代理 is not None:
            策略['https代理']=https代理
        return 代理解析(策略,诊断列表)

    @staticmethod
    def 按网址获取代理(策略:dict,网址:object)->str|None:
        '该协议没有代理、主机是环回、或命中绕过列表时直连'
        if 网址.scheme=='https':
            代理=策略['https代理'] if 'https代理' in 策略 else None
        elif 网址.scheme=='http':
            代理=策略['http代理'] if 'http代理' in 策略 else None
        else:
            代理=None
        if 代理 is None:
            return None
        主机名=网址.hostname or ''
        主机=re.sub(r'^\[|\]$','',主机名)
        主机=re.sub(r'\.$','',主机).lower()
        是环回=False
        if 主机=='localhost' or 主机.endswith('.localhost'):
            是环回=True
        elif 主机=='::1' or 主机=='::' or 主机=='0.0.0.0':
            是环回=True
        else:
            映射匹配=re.match(r'^::ffff:([0-9a-f]{1,4}):[0-9a-f]{1,4}$',主机)
            if 映射匹配 is not None:
                是环回=(int(映射匹配.group(1),16)>>8)==127
            else:
                待测=主机[7:] if 主机.startswith('::ffff:') else 主机
                是环回=环回第四版地址模式.match(待测) is not None
        if 是环回:
            return None
        绕过代理=策略['绕过代理']
        原始主机=网址.hostname or ''
        主机=re.sub(r'^\[|\]$','',原始主机)
        主机=re.sub(r'\.$','',主机).lower()
        #没写端口时 http 用 80、https 用 443，条目自己带了端口才比较
        if 网址.port is not None:
            端口=str(网址.port)
        elif 网址.scheme=='https':
            端口='443'
        else:
            端口='80'
        绕过=False
        for 原始 in re.split(r'[,\s]+',绕过代理):
            条目=原始.strip().lower()
            if 条目=='':
                continue
            if 条目=='*':
                绕过=True
                break
            if 条目.startswith('['):
                右括号=条目.find(']')
                if 右括号!=-1:
                    剩余=条目[右括号+1:]
                    拆主机=条目[1:右括号]
                    if 剩余.startswith(':'):
                        拆分=主机端口(拆主机,剩余[1:])
                    else:
                        拆分=主机端口(拆主机)
                else:
                    冒号=条目.find(':')
                    if 冒号!=-1 and 条目.find(':',冒号+1)==-1:
                        拆分=主机端口(条目[:冒号],条目[冒号+1:])
                    else:
                        拆分=主机端口(条目)
            else:
                冒号=条目.find(':')
                if 冒号!=-1 and 条目.find(':',冒号+1)==-1:
                    拆分=主机端口(条目[:冒号],条目[冒号+1:])
                else:
                    拆分=主机端口(条目)
            if 拆分.端口 is not None and 拆分.端口!=端口:
                continue
            候选=re.sub(r'^\*?\.', '',拆分.主机)
            候选=re.sub(r'\.$','',候选)
            if 候选=='':
                continue
            if 主机==候选 or 主机.endswith('.'+候选):
                绕过=True
                break
        if 绕过:
            return None
        return 代理
