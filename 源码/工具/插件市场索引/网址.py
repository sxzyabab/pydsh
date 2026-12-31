'市场索引的网址规则：规范化、图标、仓库、主页与安装来源网址'
from __future__ import annotations
lazy import re#模块层编译一次
lazy from urllib.parse import urljoin,urlparse
lazy from dataclasses import dataclass as 数据类
lazy from .读取与校验.字段 import 字段读取
lazy from .读取与校验.类型 import 市场仓库,市场PyPI来源,市场git来源

__all__=('最大内联图标字节',)

提交哈希=re.compile(r'^[0-9a-f]{40}\Z',re.ASCII)
路径段=re.compile(r'^[A-Za-z0-9._@+-]+\Z',re.ASCII)
数据图标=re.compile(r'^data:(?:image/svg\+xml|image/png|image/jpeg|image/webp);base64,([A-Za-z0-9+/]*={0,2})\Z',re.ASCII)
基64=re.compile(r'^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?\Z',re.ASCII)
最大内联图标字节=32*1024
仓库段=re.compile(r'^(?:/[^/]+){2,}\Z',re.ASCII)
压缩包=re.compile(r'\.(?:tgz|tar\.gz)\Z',re.ASCII|re.IGNORECASE)

@数据类(frozen=True)
class 绝对网址:
    '解析后的绝对网址。协议带冒号，主机小写，默认端口已省略'
    协议:str
    用户名:str
    密码:str
    路径:str
    规范链接:str

class 网址规则:
    '市场索引的网址规则：规范化、图标、仓库、主页与安装来源网址'

    @staticmethod
    def 解析绝对(文本:str)->绝对网址:
        '解析绝对网址。http(s) 必须有主机；坏主机抛出'
        部分=urlparse(文本)
        方案=部分.scheme.lower()
        if 方案=='':
            raise ValueError('不是绝对网址')
        主机=''
        端口=None
        用户=部分.username or ''
        密码=部分.password or ''
        if 方案 in ('http','https'):
            try:
                主机=部分.hostname or ''
                端口=部分.port
            except ValueError as 错误:
                raise ValueError('不是绝对网址') from 错误
            if 主机=='':
                raise ValueError('不是绝对网址')
            主机=主机.lower()
        路径=部分.path
        #http(s) 的空路径按浏览器补成 /
        if 方案 in ('http','https') and 路径=='':
            路径='/'
        return 绝对网址(方案+':',用户,密码,路径,网址规则.规范形式(文本,部分,方案,主机,端口,路径))

    @staticmethod
    def 规范形式(文本:str,部分:object,方案:str,主机:str,端口:int|None,路径:str)->str:
        '序列化成浏览器的 href。主机小写，默认端口省略，空的查询和片段仍保留记号'
        #file 保留浏览器的三斜杠；http(s) 以外的方案不做规范比较，原样返回
        if 方案=='file':
            if 部分.path.startswith('/'):
                return 'file://'+部分.path
            return 'file:'+部分.path
        if 方案 not in ('http','https'):
            return 文本
        if 端口 is None or (方案=='https' and 端口==443) or (方案=='http' and 端口==80):
            主机段=主机
        else:
            主机段=主机+':'+str(端口)
        用户段=''
        if 部分.username:
            用户段=部分.username
            if 部分.password is not None:
                用户段+=':'+部分.password
            用户段+='@'
        链接=方案+'://'+用户段+主机段+路径
        井号前=文本.split('#',1)[0]
        if '?' in 井号前:
            链接+='?'+部分.query
        if '#' in 文本:
            链接+='#'+部分.fragment
        return 链接

    @staticmethod
    def 获取源(文本:str)->str|None:
        'http(s) 的源；其他方案没有源。默认端口省略'
        部分=urlparse(文本)
        方案=部分.scheme.lower()
        if 方案 not in ('http','https'):
            return None
        try:
            主机=部分.hostname
            端口=部分.port
        except ValueError:
            return None
        if not 主机:
            return None
        主机=主机.lower()
        if 端口 is not None and not ((方案=='http' and 端口==80) or (方案=='https' and 端口==443)):
            return 方案+'://'+主机+':'+str(端口)
        return 方案+'://'+主机

    @staticmethod
    def 网页网址(值:object,路径:str,协议表:tuple)->绝对网址:
        '读绝对网址。协议必须是给出的那几个，且不能有凭据、查询或片段'
        文本=字段读取.获取字符串(值,路径)
        try:
            网址=网址规则.解析绝对(文本)
        except ValueError:
            字段读取.失败(路径,'must be an absolute URL')
        if 网址.协议 not in 协议表:
            字段读取.失败(路径,'must use '+' or '.join(协议表))
        if 网址.用户名!='' or 网址.密码!='':
            字段读取.失败(路径,'must not contain credentials')
        if '?' in 网址.规范链接 or '#' in 网址.规范链接:
            字段读取.失败(路径,'must not contain a query or fragment')
        return 网址

    @staticmethod
    def 主页网址(值:object,路径:str)->str:
        '读主页。npm homepage 常带 #readme，所以保留片段和查询'
        文本=字段读取.获取字符串(值,路径)
        try:
            网址=网址规则.解析绝对(文本)
        except ValueError:
            字段读取.失败(路径,'must be an absolute URL')
        if 网址.协议 not in ('https:','http:'):
            字段读取.失败(路径,'must use https: or http:')
        return 网址.规范链接

    @staticmethod
    def git网址(值:object,路径:str)->str:
        '读 Git 仓库网址：规范 https，至少两段路径，且不是压缩包'
        网址=网址规则.网页网址(值,路径,('https:',))
        if 网址.规范链接!=值:
            字段读取.失败(路径,'must be a canonical URL')
        if 仓库段.fullmatch(网址.路径) is None:
            字段读取.失败(路径,'must name a repository with at least two path segments')
        if 压缩包.search(网址.路径) is not None:
            字段读取.失败(路径,'must name a repository, not a tarball')
        return 网址.规范链接

    @staticmethod
    def 包路径(值:object,路径:str)->str:
        '读相对目录。段只能是字母、数字和 ._@+-，不能是 . 或 ..'
        文本=字段读取.获取字符串(值,路径)
        for 段 in 文本.split('/'):
            if 段=='.' or 段=='..' or 路径段.fullmatch(段) is None:
                字段读取.失败(路径,'must be a relative directory of letters, digits, and ._@+- segments without . or ..')
        return 文本

    @staticmethod
    def 读仓库(值:object,路径:str)->市场仓库:
        '读展示用仓库。丢掉 type 等格式未定义的成员'
        对象=字段读取.获取对象(值,路径)
        网址=网址规则.网页网址(对象['url'] if 'url' in 对象 else None,路径+'.url',('https:','http:')).规范链接
        目录=None if 'directory' not in 对象 else 网址规则.包路径(对象['directory'],路径+'.directory')
        return 市场仓库(网址,目录)

    @staticmethod
    def 读注册表网址(值:object,路径:str)->str:
        '读 http(s) 注册表的规范网址'
        return 网址规则.网页网址(值,路径,('https:','http:')).规范链接

    @staticmethod
    def 读来源(值:object,路径:str)->市场PyPI来源|市场git来源:
        '读一个精确版本的安装来源'
        对象=字段读取.获取对象(值,路径)
        种类=对象['type'] if 'type' in 对象 else None
        if 种类=='pypi':
            注册表=None if 'registry' not in 对象 else 网址规则.读注册表网址(对象['registry'],路径+'.registry')
            return 市场PyPI来源(注册表)
        if 种类=='git':
            提交=字段读取.获取字符串(对象['commit'] if 'commit' in 对象 else None,路径+'.commit')
            if 提交哈希.fullmatch(提交) is None:
                字段读取.失败(路径+'.commit','must be a lowercase 40-hex-digit commit SHA')
            包目录=None if 'path' not in 对象 else 网址规则.包路径(对象['path'],路径+'.path')
            网址=网址规则.git网址(对象['url'] if 'url' in 对象 else None,路径+'.url')
            return 市场git来源(网址,提交,包目录)
        字段读取.失败(路径+'.type','must be "pypi" or "git"')

    @staticmethod
    def 图标(值:object,路径:str,索引链接:str)->str:
        '读图标。data 网址校验 base64 与 32KiB；相对引用相对索引网址解析'
        文本=字段读取.获取字符串(值,路径)
        if 文本.startswith('data:'):
            匹配=数据图标.fullmatch(文本)
            载荷=None if 匹配 is None else 匹配.group(1)
            if 载荷 is None or 载荷=='' or 基64.fullmatch(载荷) is None:
                字段读取.失败(路径,'must be a base64 SVG, PNG, JPEG, or WebP data URL')
            if 载荷.endswith('=='):
                填充=2
            elif 载荷.endswith('='):
                填充=1
            else:
                填充=0
            #用填充个数估计解码字节，和 32KiB 上限比，这里不真正解码
            字节数=len(载荷)/4*3-填充
            if 字节数>最大内联图标字节:
                字段读取.失败(路径,'must not exceed '+str(最大内联图标字节//1024)+' KiB of decoded bytes')
            return 文本
        try:
            绝对=urljoin(索引链接,文本)
            解析=网址规则.解析绝对(绝对)
        except ValueError:
            字段读取.失败(路径,'must be a URL reference')
        绝对源=网址规则.获取源(绝对)
        if 解析.协议!='https:' and (绝对源 is None or 绝对源!=网址规则.获取源(索引链接)):
            字段读取.失败(路径,'must resolve to https or the index origin')
        return 解析.规范链接
