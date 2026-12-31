'安装规格在交给包管理器之前的形态。规格是一条包地址：PyPI 发行名、绝对路径、仓库地址或压缩包'
from __future__ import annotations
lazy import os,re
lazy from dataclasses import dataclass as 数据类
lazy from ..异常 import 非法安装规格错误

lazy from ....工具.值 import 解析元类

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
        规格=原始.strip()
        if 规格=='':
            raise 非法安装规格错误(规格,'包规格不能为空')
        路径=re.sub(r'^(?:file|link):','',规格,count=1)
        if 路径!=规格 or os.path.isabs(路径):
            if not os.path.isabs(路径):
                raise 非法安装规格错误(规格,'本地路径必须是绝对路径')
            if 压缩包规格.search(路径) is not None:
                return 安装规格('tarball',规格,路径,True)
            return 安装规格('path',规格,路径,True)
        if re.search(r'^\.{1,2}(?:[\\/]|$)',规格) is not None:
            raise 非法安装规格错误(规格,'本地路径必须是绝对路径')
        是仓库地址=(仓库简写模式.search(规格) is not None) or (仓库网址模式.search(规格) is not None) or (托管仓库网址.search(规格) is not None)
        if 是仓库地址 and 压缩包规格.search(规格) is None:
            from urllib.parse import urlparse
            简写=仓库简写捕获.match(规格)
            if 简写 is not None:
                简写名=简写.group(1).lower()
                if 简写名 in 仓库简写主机:
                    主机=仓库简写主机[简写名]
                else:
                    用户主机匹配=仓库用户主机模式.match(规格)
                    if 用户主机匹配 is not None:
                        主机=用户主机匹配.group(1).lower()
                    else:
                        主机=urlparse(re.sub(r'^git\+','',规格,count=1,flags=re.IGNORECASE|re.ASCII)).netloc
            else:
                用户主机匹配=仓库用户主机模式.match(规格)
                if 用户主机匹配 is not None:
                    主机=用户主机匹配.group(1).lower()
                else:
                    主机=urlparse(re.sub(r'^git\+','',规格,count=1,flags=re.IGNORECASE|re.ASCII)).netloc
            return 安装规格('git',规格,主机=主机,带主机=True)
        if re.search(r'^https?:\/\/',规格,re.IGNORECASE|re.ASCII) is not None:
            if 压缩包规格.search(规格) is not None:
                from urllib.parse import urlparse
                return 安装规格('tarball',规格,主机=urlparse(规格).netloc,带主机=True)
            raise 非法安装规格错误(规格,'URL 必须指向 git 仓库或压缩包')
        匹配=要求模式.match(规格)
        if 匹配 is None:
            raise 非法安装规格错误(规格,'不是注册表接受的包名')
        名称=匹配.group(1)
        范围=(匹配.group(3) or '').strip()
        if len(名称)>包名最大长度 or 包名模式.search(名称) is None:
            raise 非法安装规格错误(规格,'不是注册表接受的包名')
        if 范围 is None or 范围=='':
            return 安装规格('registry',规格,名称=名称,带名称=True)
        return 安装规格('registry',规格,名称=名称,带名称=True,范围=范围,带范围=True)

__all__=['非法安装规格错误']

仓库简写模式=re.compile(r'^(?:github|gitlab|bitbucket|gist):',re.IGNORECASE|re.ASCII)
仓库网址模式=re.compile(r'^git(?:\+[a-z]+)?:\/\/|^git@[^:]+:',re.IGNORECASE|re.ASCII)
托管仓库网址=re.compile(r'^https?:\/\/[^/]+\/[^/]+\/[^/#]+(?:\.git)?(?:#.*)?$',re.IGNORECASE|re.ASCII)
仓库简写主机={'github':'github.com','gitlab':'gitlab.com','bitbucket':'bitbucket.org','gist':'gist.github.com'}
仓库简写捕获=re.compile(r'^([a-z]+):',re.IGNORECASE|re.ASCII)
仓库用户主机模式=re.compile(r'^git@([^:]+):',re.IGNORECASE|re.ASCII)
压缩包规格=re.compile(r'\.(?:whl|zip|tar\.gz|tgz)(?:#.*)?$',re.IGNORECASE|re.ASCII)
包名模式=re.compile(r'^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$',re.ASCII)
包名最大长度=200
要求模式=re.compile(r'^([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*(.*)$',re.ASCII)

