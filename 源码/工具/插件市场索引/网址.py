'市场索引的网址规则：规范化、图标、仓库、主页与安装来源网址'
import re#模块层编译一次
from urllib.parse import urljoin,urlparse
from .读取与校验.字段 import 失败,获取对象,获取字符串,可选,未提供

__all__=('最大内联图标字节',)

提交哈希=re.compile(r'^[0-9a-f]{40}\Z',re.ASCII)
路径段=re.compile(r'^[A-Za-z0-9._@+-]+\Z',re.ASCII)
数据图标=re.compile(r'^data:(?:image/svg\+xml|image/png|image/jpeg|image/webp);base64,([A-Za-z0-9+/]*={0,2})\Z',re.ASCII)
基64=re.compile(r'^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?\Z',re.ASCII)
最大内联图标字节=32*1024
仓库段=re.compile(r'^(?:/[^/]+){2,}\Z',re.ASCII)
压缩包=re.compile(r'\.(?:tgz|tar\.gz)\Z',re.ASCII|re.IGNORECASE)

def 解析绝对(文本):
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
    return {
        'protocol':方案+':',
        'username':用户,
        'password':密码,
        'pathname':路径,
        'href':规范形式(文本,部分,方案,主机,端口,路径),
    }

def 规范形式(文本,部分,方案,主机,端口,路径):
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

def 获取源(文本):
    'http(s) 的源；其他方案是 null。默认端口省略'
    部分=urlparse(文本)
    方案=部分.scheme.lower()
    if 方案 not in ('http','https'):
        return 'null'
    try:
        主机=部分.hostname
        端口=部分.port
    except ValueError:
        return 'null'
    if not 主机:
        return 'null'
    主机=主机.lower()
    if 端口 is not None and not ((方案=='http' and 端口==80) or (方案=='https' and 端口==443)):
        return 方案+'://'+主机+':'+str(端口)
    return 方案+'://'+主机

#失败原因保持规则原文，调用方按这句英文比对
def 网页网址(值,路径,协议表):
    '读绝对网址。协议必须是给出的那几个，且不能有凭据、查询或片段'
    文本=获取字符串(值,路径)
    try:
        网址=解析绝对(文本)
    except ValueError:
        失败(路径,'must be an absolute URL')
    if 网址['protocol'] not in 协议表:
        失败(路径,'must use '+' or '.join(协议表))
    if 网址['username']!='' or 网址['password']!='':
        失败(路径,'must not contain credentials')
    if '?' in 网址['href'] or '#' in 网址['href']:
        失败(路径,'must not contain a query or fragment')
    return 网址

def 主页网址(值,路径):
    '读主页。npm homepage 常带 #readme，所以保留片段和查询'
    文本=获取字符串(值,路径)
    try:
        网址=解析绝对(文本)
    except ValueError:
        失败(路径,'must be an absolute URL')
    if 网址['protocol'] not in ('https:','http:'):
        失败(路径,'must use https: or http:')
    return 网址['href']

def git网址(值,路径):
    '读 Git 仓库网址：规范 https，至少两段路径，且不是压缩包'
    网址=网页网址(值,路径,('https:',))
    if 网址['href']!=值:
        失败(路径,'must be a canonical URL')
    if 仓库段.fullmatch(网址['pathname']) is None:
        失败(路径,'must name a repository with at least two path segments')
    if 压缩包.search(网址['pathname']) is not None:
        失败(路径,'must name a repository, not a tarball')
    return 网址['href']

def 包路径(值,路径):
    '读相对目录。段只能是字母、数字和 ._@+-，不能是 . 或 ..'
    文本=获取字符串(值,路径)
    for 段 in 文本.split('/'):
        if 段=='.' or 段=='..' or 路径段.fullmatch(段) is None:
            失败(路径,'must be a relative directory of letters, digits, and ._@+- segments without . or ..')
    return 文本

def 读仓库(值,路径):
    '读展示用仓库。丢掉 type 等格式未定义的成员'
    对象=获取对象(值,路径)
    网址=网页网址(对象['url'] if 'url' in 对象 else 未提供,路径+'.url',('https:','http:'))['href']
    目录=可选(对象,'directory',路径,包路径)
    结果={'url':网址}
    if 目录 is not 未提供:
        结果['directory']=目录
    return 结果

def 读来源(值,路径):
    '读一个精确版本的安装来源'
    对象=获取对象(值,路径)
    种类=对象.get('type')
    if 种类=='npm':
        def 读注册表(成员,位于):
            '读 http(s) 注册表的规范网址'
            return 网页网址(成员,位于,('https:','http:'))['href']
        注册表=可选(对象,'registry',路径,读注册表)
        结果={'type':'npm'}
        if 注册表 is not 未提供:
            结果['registry']=注册表
        return 结果
    if 种类=='git':
        提交=获取字符串(对象['commit'] if 'commit' in 对象 else 未提供,路径+'.commit')
        if 提交哈希.fullmatch(提交) is None:
            失败(路径+'.commit','must be a lowercase 40-hex-digit commit SHA')
        包目录=可选(对象,'path',路径,包路径)
        结果={'type':'git','url':git网址(对象['url'] if 'url' in 对象 else 未提供,路径+'.url'),'commit':提交}
        if 包目录 is not 未提供:
            结果['path']=包目录
        return 结果
    失败(路径+'.type','must be "npm" or "git"')

def 图标(值,路径,索引链接):
    '读图标。data 网址校验 base64 与 32KiB；相对引用相对索引网址解析'
    文本=获取字符串(值,路径)
    if 文本.startswith('data:'):
        匹配=数据图标.fullmatch(文本)
        载荷=None if 匹配 is None else 匹配.group(1)
        if 载荷 is None or 载荷=='' or 基64.fullmatch(载荷) is None:
            失败(路径,'must be a base64 SVG, PNG, JPEG, or WebP data URL')
        if 载荷.endswith('=='):
            填充=2
        elif 载荷.endswith('='):
            填充=1
        else:
            填充=0
        #用填充个数估计解码字节，和 32KiB 上限比，这里不真正解码
        字节数=len(载荷)/4*3-填充
        if 字节数>最大内联图标字节:
            失败(路径,'must not exceed '+str(最大内联图标字节//1024)+' KiB of decoded bytes')
        return 文本
    try:
        绝对=urljoin(索引链接,文本)
        解析=解析绝对(绝对)
    except ValueError:
        失败(路径,'must be a URL reference')
    if 解析['protocol']!='https:' and (获取源(绝对)=='null' or 获取源(绝对)!=获取源(索引链接)):
        失败(路径,'must resolve to https or the index origin')
    return 解析['href']
