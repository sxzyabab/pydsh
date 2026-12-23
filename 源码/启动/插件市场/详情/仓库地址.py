'仓库地址：从网址或简写认出仓库，并规范清单里的 repository 声明'
from __future__ import annotations
import posixpath,re
from dataclasses import dataclass as 数据类
from dataclasses import replace as 换字段
from urllib.parse import urlparse

@数据类(frozen=True)
class 托管信息:
    '已知托管站的种类。gist 只有种类'
    种类:str
    主机域:object=None
    用户:object=None
    项目:object=None

@数据类(frozen=True)
class 仓库记录:
    '一个可克隆的仓库。目录只在清单或详情位置上才有'
    主机:str
    项目:str
    网址:str
    目录:object=None

@数据类(frozen=True)
class 详情位置:
    '读详情时的目录、仓库和文件源。仓库可以是记录、manifest 或空'
    目录:str=''
    仓库:object=None
    文件源:object=None

@数据类(frozen=True)
class 仓库读取选项:
    '详情仓库的时限、GitLab 主机和克隆缓存'
    超时毫秒:object
    寿命:object
    GitLab主机列表:object
    缓存:object

__all__=['仓库于','清单仓库']

已知托管={#简写与站点到域
    'github':'github.com','gitlab':'gitlab.com','bitbucket':'bitbucket.org','gist':'gist.github.com',
}

def 去掉片段(网址:str)->str:
    '片段指修订，不属于仓库'
    return re.sub(r'#.*$','',网址)

def 路径段(路径:str)->list:
    '去掉空段和尾部 .git'
    段表=[段 for 段 in 路径.split('/') if 段!='']
    if len(段表)>0 and 段表[-1].endswith('.git'):
        段表[-1]=段表[-1][:-4]
        if 段表[-1]=='':
            段表.pop()
    return 段表

def 托管信息(地址:str)->托管信息|None:
    'github、gitlab、bitbucket、gist 的拥有者与项目。gist 只标记种类'
    #简写先认托管；gist 不是仓库，gitlab 的项目含子组
    简写=re.match(r'^(github|gitlab|bitbucket|gist):(.+)$',地址,re.IGNORECASE)
    if 简写 is not None:
        种类=简写.group(1).lower()
        if 种类=='gist':
            return 托管信息('gist')
        段表=路径段(简写.group(2))
        if len(段表)<2:
            return None
        项目=段表[1] if 种类!='gitlab' else '/'.join(段表[1:])#gitlab 允许子组
        return 托管信息(种类,已知托管[种类],段表[0],项目)
    #git@ 与网址去掉 www；GitLab 的页面后缀留给后面的通用解析
    远程=re.match(r'^git@([^:]+):(.+)$',地址)
    if 远程 is not None:
        主机=远程.group(1).lower()
        if 主机.startswith('www.'):
            主机=主机[4:]
        段表=路径段(远程.group(2))
    else:
        去掉协议=re.sub(r'^git\+','',地址)
        if '://' not in 去掉协议:
            return None
        解析=urlparse(去掉协议)
        主机=解析.hostname.lower() if isinstance(解析.hostname,str) else ''
        if 主机.startswith('www.'):
            主机=主机[4:]
        段表=路径段(解析.path)
    if 主机 in ('gist.github.com',):
        return 托管信息('gist')
    if 主机 not in ('github.com','gitlab.com','bitbucket.org'):
        return None
    if '/-/' in 地址 and 主机=='gitlab.com':#页面后缀交给通用解析剥掉
        return None
    if len(段表)<2:
        return None
    #已知站收成拥有者与项目；非 gitlab 丢掉仓库以下的页面段
    if 主机=='gitlab.com':
        项目='/'.join(段表[1:])
    else:
        段表=段表[:2]
        项目=段表[1]
    种类={'github.com':'github','gitlab.com':'gitlab','bitbucket.org':'bitbucket'}[主机]
    return 托管信息(种类,主机,段表[0],项目)

def 仓库于(网址:str)->仓库记录|None:
    '网址或简写指向的仓库。gist、其它协议、路径不足两段则没有'
    声明=去掉片段(网址)
    托管=托管信息(声明)
    if 托管 is not None:
        if 托管.种类=='gist':
            return None
        项目=托管.用户+'/'+托管.项目
        return 仓库记录(托管.主机域.lower(),项目,'https://'+托管.主机域+'/'+项目+'.git')
    地址=re.sub(r'^git\+','',声明)
    解析=urlparse(地址)
    if 解析.scheme=='' or 解析.netloc=='':
        return None
    项目路径=re.sub(r'/-/.*$','',解析.path)
    项目路径=项目路径.strip('/')
    项目路径=re.sub(r'\.git$','',项目路径)
    if 解析.scheme not in ('https','http'):
        return None
    if 解析.username not in (None,'') or 解析.password not in (None,''):
        return None
    if len([段 for 段 in 项目路径.split('/') if 段!=''])<2:
        return None
    return 仓库记录(解析.hostname.lower(),项目路径,解析.scheme+'://'+解析.netloc+'/'+项目路径+'.git')

def 规范化目录(目录:str)->str|None:
    '用 / 分隔、没有空段和 .、.. 的目录。走出根则没有'
    规范=posixpath.normalize(目录.replace('\\','/')).rstrip('/')
    if 规范 in ('.',''):
        return ''
    if 规范=='..' or 规范.startswith('../') or posixpath.isabs(规范):
        return None
    return 规范

def 清单仓库(值:object)->仓库记录|None:
    '清单 repository 收成仓库与目录。directory 走出仓库则当成根'
    if isinstance(值,dict):
        声明=值.get('url')
        目录值=值.get('directory')
    else:
        声明=值
        目录值=None
    if not isinstance(声明,str):
        return None
    仓库=仓库于(声明)
    if 仓库 is None:
        return None
    目录=''
    if isinstance(目录值,str):
        规范=规范化目录(目录值)
        目录='' if 规范 is None else 规范
    return 换字段(仓库,目录=目录)
