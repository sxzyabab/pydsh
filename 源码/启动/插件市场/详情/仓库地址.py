'仓库地址：从网址或简写认出仓库，并规范清单里的 repository 声明'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import urlparse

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

__all__=['仓库地址工具','路径段工具']


已知托管={#简写与站点到域
    'github':'github.com','gitlab':'gitlab.com','bitbucket':'bitbucket.org','gist':'gist.github.com',
}

class 路径段工具:
    '仓库路径的分段'
    @staticmethod
    def 路径段(路径:str)->list:
        '去掉空段和尾部 .git'
        段表=[段 for 段 in 路径.split('/') if 段!='']
        if len(段表)>0 and 段表[-1].endswith('.git'):
            段表[-1]=段表[-1][:-4]
            if 段表[-1]=='':
                段表.pop()
        return 段表

class 仓库地址工具:
    '从网址或简写认出仓库'
    @staticmethod
    def 仓库于(网址:str)->仓库记录|None:
        '网址或简写指向的仓库。gist、其它协议、路径不足两段则没有'
        声明=re.sub(r'#.*$','',网址)
        地址=声明
        简写=re.match(r'^(github|gitlab|bitbucket|gist):(.+)$',地址,re.IGNORECASE)
        托管=None
        if 简写 is not None:
            种类=简写.group(1).lower()
            if 种类=='gist':
                托管=托管信息('gist')
            else:
                段表=路径段工具.路径段(简写.group(2))
                if len(段表)>=2:
                    项目=段表[1] if 种类!='gitlab' else '/'.join(段表[1:])#gitlab 允许子组
                    托管=托管信息(种类,已知托管[种类],段表[0],项目)
        else:
            远程=re.match(r'^git@([^:]+):(.+)$',地址)
            if 远程 is not None:
                主机=远程.group(1).lower()
                if 主机.startswith('www.'):
                    主机=主机[4:]
                段表=路径段工具.路径段(远程.group(2))
            else:
                去掉协议=re.sub(r'^git\+','',地址)
                if '://' not in 去掉协议:
                    主机=''
                    段表=[]
                else:
                    解析简写=urlparse(去掉协议)
                    主机=解析简写.hostname.lower() if isinstance(解析简写.hostname,str) else ''
                    if 主机.startswith('www.'):
                        主机=主机[4:]
                    段表=路径段工具.路径段(解析简写.path)
            if 主机 in ('gist.github.com',):
                托管=托管信息('gist')
            elif 主机 in ('github.com','gitlab.com','bitbucket.org') and not ('/-/' in 地址 and 主机=='gitlab.com') and len(段表)>=2:
                if 主机=='gitlab.com':
                    项目='/'.join(段表[1:])
                else:
                    段表=段表[:2]
                    项目=段表[1]
                种类={'github.com':'github','gitlab.com':'gitlab','bitbucket.org':'bitbucket'}[主机]
                托管=托管信息(种类,主机,段表[0],项目)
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
