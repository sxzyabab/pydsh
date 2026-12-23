'一条收到的消息能让本机取哪些媒体来源。入站媒体由写消息的人选择，所以两处能碰到本机资源以外的来源默认拒绝：file: 指向本机路径，http(s) 主机落在回环、私有、链路本地或组播地址时会摸到本机网络'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import ipaddress,re
if 仅类型检查:
    from .协议 import 媒体来源配置
from urllib.parse import urlsplit

__all__=['来源被拒错误','准入来源','系统解析器','是公网地址']


class 来源被拒错误(Exception):
    '一条收到的消息点名了本部署不取的来源'


_主机形态=re.compile(r'^[A-Za-z0-9._-]+\Z',re.ASCII)


def 系统解析器(主机名:str)->list:
    '系统解析器给出的该主机的全部地址'
    import socket
    结果=[]
    for 项 in socket.getaddrinfo(主机名,None):
        地址=项[4][0]
        if 地址 not in 结果:
            结果.append(地址)
    return 结果


def 是公网地址(地址:str)->bool:
    '地址是否落在全部受保护网段之外。IPv4 嵌入的 IPv6 形式按其 IPv4 部分判'
    try:
        解析=ipaddress.ip_address(地址)
    except ValueError:
        return False
    if isinstance(解析,ipaddress.IPv6Address):
        if 解析.ipv4_mapped is not None:
            return 是公网地址(str(解析.ipv4_mapped))
        if 解析.sixtofour is not None:
            return 是公网地址(str(解析.sixtofour))
        if 解析.teredo is not None:
            return 是公网地址(str(解析.teredo[1]))
    if 解析.is_loopback or 解析.is_private or 解析.is_link_local or 解析.is_multicast:
        return False
    if 解析.is_unspecified or 解析.is_reserved:
        return False
    return True


def 准入来源(来源:str,策略:媒体来源配置,选项:dict):
    '来源可以让本机取回时才返回。拒掉时抛来源被拒错误并点名放行它的那个开关'
    文本=来源.strip()
    拆开=urlsplit(文本)
    协议=拆开.scheme
    if 协议 in ('data','base64'):
        return
    if 协议=='satori':
        接收方=选项.get('receiver')
        if 接收方 is not None:
            前缀=接收方['platform']+'/'+接收方['selfId']+'/'
            if 拆开.path.startswith(前缀):
                return
        raise 来源被拒错误(预览(文本)+' 不是收到这条消息的机器人的资源；收到的消息不能让它读别的机器人的资源')
    if 协议=='file':
        if 策略.文件 is True:
            return
        raise 来源被拒错误(预览(文本)+' 指向本机路径，收到的消息不能让本机去读它（media.source.file 关着）')
    if 协议 in ('http','https'):
        if 策略.内部 is True:
            return
        拒掉内部地址(拆开,选项.get('resolve') or 系统解析器,选项['timeout'])
        return
    raise 来源被拒错误(预览(文本)+f' 用了 {协议} 协议，本部署不为收到的消息取这种来源')


def 拒掉内部地址(拆开:object,解析:可调用,超时毫秒:object):
    '主机任一地址不公网就拒掉；解析不出来也拒掉，本规则不把分不清的名字交给取回'
    主机名=(拆开.hostname or '').strip('[]')
    if 主机名=='':
        raise 来源被拒错误(预览(拆开.geturl())+' 没有主机名')
    if _主机形态.fullmatch(主机名) is None:
        raise 来源被拒错误(预览(拆开.geturl())+' 的主机名不是本规则能分类的形态')
    try:
        地址列表=解析(主机名)
    except OSError as 错误:
        raise 来源被拒错误(预览(拆开.geturl())+f' 解析不出来，本规则不把分不清的来源交给取回：{错误}') from None
    if len(地址列表)==0:
        raise 来源被拒错误(预览(拆开.geturl())+' 解析不出任何地址，本规则不把分不清的来源交给取回')
    for 地址 in 地址列表:
        if 是公网地址(地址):
            continue
        raise 来源被拒错误(预览(拆开.geturl())+f' 落到 {地址}，非公网地址，收到的消息不能让本机访问（media.source.internal 关着）')


def 预览(来源:str)->str:
    '一段来源缩短到能进诊断的长度（data 网址可能几百 KB）'
    文本=来源.strip()
    return 文本 if len(文本)<=120 else 文本[:120]+'…'
