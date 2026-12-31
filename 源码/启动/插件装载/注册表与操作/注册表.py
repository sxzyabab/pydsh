'一次包操作按何顺序询问哪些索引源，以及失败未能触及什么。索引源是包的下载源网址'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from urllib.parse import urlparse,urlunparse
lazy from ..异常 import 注册表错误
if 仅类型检查:
    from ..安装流程.安装规格 import 安装规格

__all__=[
    '官方PyPI索引','PyPI镜像索引','npmmirror注册表','注册表网址',
    '规范化注册表','注册表计划工具','归因失败工具',
]

官方PyPI索引='https://pypi.org/simple/'
PyPI镜像索引='https://pypi.tuna.tsinghua.edu.cn/simple/'
npmmirror注册表='https://registry.npmmirror.com/'#上游 NPMMIRROR_REGISTRY，公共文件源比较用它
注册表网址=re.compile(r'^https?://\S+\Z',re.ASCII)
下一注册表种类=frozenset(('network','timeout','not-found','no-matching-version'))
错误行=re.compile(r'ERROR|error:|Could not find a version|No matching distribution|Temporary failure|Connection|timed out',re.ASCII)

def 规范化注册表(网址:str)->str:
    '解析为 pip 比较用形态：小写主机、尾斜杠'
    try:
        解析=urlparse(网址)
    except ValueError:
        解析=None
    if 解析 is None or 解析.scheme not in ('http','https'):
        raise 注册表错误('索引源必须是 http(s) URL：'+网址)
    路径=解析.path
    if not 路径.endswith('/'):
        路径=路径+'/'
    return urlunparse((解析.scheme,解析.netloc.lower(),路径,解析.params,解析.query,解析.fragment))

class 注册表计划工具:
    '一次操作询问的索引源顺序'
    @staticmethod
    def 注册表计划(请求:str|None,注册表现状:dict)->list:
        '一次操作从先到后询问的索引源，永不为空'
        自身值=None if 注册表现状['resolved'] is None else 规范化注册表(注册表现状['resolved'])
        回退=[规范化注册表(注册表项) for 注册表项 in 注册表现状['fallbackRegistries']]
        自身公开=自身值 is not None and (自身值==官方PyPI索引 or 自身值 in 回退)
        def 比较键(注册表:str|None)->str|None:
            'pip 自有配置在已知时代表它所命名的网址'
            return 自身值 if 注册表 is None else 规范化注册表(注册表)
        排好的注册表=[]
        比较键表=[]
        for 注册表 in [注册表现状['registry']]+list(注册表现状['fallbackRegistries']):
            if 注册表 is None and not 自身公开:
                continue
            当前键=比较键(注册表)
            if 当前键 in 比较键表:
                continue
            排好的注册表.append(None if 注册表 is None else 规范化注册表(注册表))
            比较键表.append(当前键)
        第一=注册表现状['registry'] if 请求 is None else 请求
        第一键=比较键(第一)
        规范第一=None if 第一 is None else 规范化注册表(第一)
        if (第一 is None or 第一键==自身值) and not 自身公开:
            return [规范第一]
        if 第一键 not in 比较键表:
            return [规范第一]
        return [规范第一]+[注册表项 for 下标,注册表项 in enumerate(排好的注册表) if 比较键表[下标]!=第一键]

class 归因失败工具:
    '失败未能触及的对象'
    @staticmethod
    def 归因失败(种类:str,日志:str,规格:安装规格)->str:
        '失败未能触及或得到回答的对象：registry / spec-host / other'
        if 种类 not in 下一注册表种类:
            return 'other'
        主机=None
        if 规格.种类 in ('git','tarball') and 规格.带主机 and 规格.主机 is not None:
            主机=规格.主机.lower()
        if 主机 is None:
            return 'registry'
        点名=False
        for 日志行 in 日志.split('\n'):
            if 错误行.search(日志行) is not None and 主机 in 日志行.lower():
                点名=True
                break
        return 'spec-host' if 点名 else 'registry'
