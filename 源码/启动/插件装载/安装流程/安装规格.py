'安装规格在交给包管理器之前的形态。规格是一条包地址：注册表包名、绝对路径、仓库地址或压缩包'
from __future__ import annotations
import os,re
from dataclasses import dataclass as 数据类
from ..异常 import 非法安装规格错误

from ....工具.值 import 解析元类

@数据类(frozen=True)
class 安装规格(metaclass=解析元类):
    '一条已解析的包地址。缺席的栏不出现在种类里'
    种类:str
    规格:str
    路径:object=None
    带路径:bool=False
    主机:object=None
    带主机:bool=False
    名称:object=None
    带名称:bool=False
    范围:object=None
    带范围:bool=False

    @classmethod
    def 从原始(类,原始:str)->安装规格:
        '把原始文本解析成安装规格'
        return 解析安装规格(原始)

__all__=['非法安装规格错误','解析安装规格','解析仓库主机','依赖规格']

仓库简写模式=re.compile(r'^(?:github|gitlab|bitbucket|gist):',re.IGNORECASE|re.ASCII)
仓库网址模式=re.compile(r'^git(?:\+[a-z]+)?:\/\/|^git@[^:]+:',re.IGNORECASE|re.ASCII)
托管仓库网址=re.compile(r'^https?:\/\/[^/]+\/[^/]+\/[^/#]+(?:\.git)?(?:#.*)?$',re.IGNORECASE|re.ASCII)
仓库简写主机={'github':'github.com','gitlab':'gitlab.com','bitbucket':'bitbucket.org','gist':'gist.github.com'}
仓库简写捕获=re.compile(r'^([a-z]+):',re.IGNORECASE|re.ASCII)
仓库用户主机模式=re.compile(r'^git@([^:]+):',re.IGNORECASE|re.ASCII)
压缩包规格=re.compile(r'\.(?:tgz|tar\.gz)(?:#.*)?$',re.IGNORECASE|re.ASCII)
包名模式=re.compile(r'^(?:@[a-z0-9][a-z0-9._~-]*\/)?[a-z0-9][a-z0-9._~-]*$',re.ASCII)
包名最大长度=214
非注册表值=re.compile(r'^(?!(?:npm|jsr|workspace|catalog):)[a-z][a-z0-9+.-]*:|^[^@/:\s]+@[^:/\s]+:',re.IGNORECASE|re.ASCII)
HTTP用户信息=re.compile(r'^((?:git\+)?https?://)[^/]*@',re.IGNORECASE|re.ASCII)

def 构造非法规格(规格:str,理由:str)->非法安装规格错误:
    '构造拒绝'
    return 非法安装规格错误(规格,理由)

def 解析仓库主机(规格:str)->str:
    '仓库规格克隆自的主机：简写主机、安全复制形态或网址主机'
    from urllib.parse import urlparse
    简写=仓库简写捕获.match(规格)
    if 简写 is not None:
        简写名=简写.group(1).lower()
        if 简写名 in 仓库简写主机:
            return 仓库简写主机[简写名]
    用户主机匹配=仓库用户主机模式.match(规格)
    if 用户主机匹配 is not None:
        return 用户主机匹配.group(1).lower()
    return urlparse(re.sub(r'^git\+','',规格,count=1,flags=re.IGNORECASE|re.ASCII)).netloc

def 解析安装规格(原始:str)->安装规格:
    '读出规格形态。路径必须绝对：浏览器工作目录对人不成立，相对路径若相对配置档会指进配置档内'
    #空规格直接拒绝；file、link 或绝对路径分成压缩包和目录
    规格=原始.strip()
    if 规格=='':
        raise 构造非法规格(规格,'包规格不能为空')
    路径=re.sub(r'^(?:file|link):','',规格,count=1)
    if 路径!=规格 or os.path.isabs(路径):
        if not os.path.isabs(路径):
            raise 构造非法规格(规格,'本地路径必须是绝对路径')
        if 压缩包规格.search(路径) is not None:
            return 安装规格('tarball',规格,路径,True)
        return 安装规格('path',规格,路径,True)
    if re.search(r'^\.{1,2}(?:[\\/]|$)',规格) is not None:
        raise 构造非法规格(规格,'本地路径必须是绝对路径')
    #仓库地址记成 git；http(s) 只接受压缩包
    是仓库地址=(仓库简写模式.search(规格) is not None) or (仓库网址模式.search(规格) is not None) or (托管仓库网址.search(规格) is not None)
    if 是仓库地址 and 压缩包规格.search(规格) is None:
        return 安装规格('git',规格,主机=解析仓库主机(规格),带主机=True)
    if re.search(r'^https?:\/\/',规格,re.IGNORECASE|re.ASCII) is not None:
        if 压缩包规格.search(规格) is not None:
            from urllib.parse import urlparse
            return 安装规格('tarball',规格,主机=urlparse(规格).netloc,带主机=True)
        raise 构造非法规格(规格,'URL 必须指向 git 仓库或 tarball')
    #剩下的是注册表包名，@ 后的版本范围不能是空串
    艾特=规格.find('@',1)
    名称=规格 if 艾特==-1 else 规格[:艾特]
    范围=None if 艾特==-1 else 规格[艾特+1:]
    if len(名称)>包名最大长度 or 包名模式.search(名称) is None:
        raise 构造非法规格(规格,'不是注册表接受的包名')
    if 范围=='':
        raise 构造非法规格(规格,'@ 后面的版本不能为空')
    if 范围 is None:
        return 安装规格('registry',规格,名称=名称,带名称=True)
    return 安装规格('registry',规格,名称=名称,带名称=True,范围=范围,带范围=True)

def 依赖规格(名称:str,记下的规格:str,配置目录:str,包名:str|None=None)->str:
    '配置清单记下的依赖值收成包管理器 add 接受的规格'
    if 包名 is None:
        包名=名称
    本地=re.search(r'^(file|link):(.*)$',记下的规格,re.DOTALL|re.ASCII)
    if 本地 is not None:
        路径=本地.group(2)
        if 路径=='~' or 路径.startswith('~/') or 路径.startswith('~\\'):
            路径=os.path.expanduser('~')+路径[1:]
        规格=本地.group(1)+':'+os.path.abspath(os.path.join(配置目录,路径))
    elif 非注册表值.search(记下的规格) is not None:
        规格=HTTP用户信息.sub(r'\1',记下的规格,count=1)
    else:
        return 名称+'@'+记下的规格
    if 包名==名称:
        return 规格
    return 名称+'@'+规格
