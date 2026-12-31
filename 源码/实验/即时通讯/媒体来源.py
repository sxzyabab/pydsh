'一条收到的消息能让本机取哪些媒体来源。入站媒体由写消息的人选择，所以两处能碰到本机资源以外的来源默认拒绝：file: 指向本机路径，http(s) 主机落在回环、私有、链路本地或组播地址时会摸到本机网络'
from __future__ import annotations
lazy import re

__all__=['来源被拒错误','解析器工具','来源预览工具','主机形态']


class 来源被拒错误(Exception):
    '一条收到的消息点名了本部署不取的来源'


主机形态=re.compile(r'^[A-Za-z0-9._-]+\Z',re.ASCII)


class 解析器工具:
    '系统解析器给出的主机地址'
    @staticmethod
    def 系统解析器(主机名:str)->list:
        '系统解析器给出的该主机的全部地址'
        import socket
        结果=[]
        for 项 in socket.getaddrinfo(主机名,None):
            地址=项[4][0]
            if 地址 not in 结果:
                结果.append(地址)
        return 结果


class 来源预览工具:
    '诊断里能放下的来源片段'
    @staticmethod
    def 预览(来源:str)->str:
        '一段来源缩短到能进诊断的长度（data 网址可能几百 KB）'
        文本=来源.strip()
        return 文本 if len(文本)<=120 else 文本[:120]+'…'
