'侧边会话在右栏里的资源地址，以及按地址持留子会话的提供方'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from urllib.parse import quote as 网址编码,unquote as 网址解码
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['侧边会话地址前缀','生成侧边会话地址','解析侧边会话地址','注册侧边会话资源']

侧边会话地址前缀='dsh-resource://sidechat/session/'#协议名是跨包身份，保持原文
编码安全集="-_.!~*'()"


def 生成侧边会话地址(子标识:object)->str:
    '子会话标识编成一段路径，斜杠与问号不会串到地址结构里'
    return 侧边会话地址前缀+网址编码(str(子标识),safe=编码安全集)


def 解析侧边会话地址(地址:object)->str|None:
    '坏地址与外来协议一律没有，其余交回子会话标识'
    if not isinstance(地址,str) or not 地址.startswith(侧边会话地址前缀):
        return None
    编码=地址[len(侧边会话地址前缀):]
    if 编码=='':
        return None
    for 字符 in 编码:
        if 字符 in '/?#':
            return None
    return 网址解码(编码)


def 注册侧边会话资源(上下文:上下文,已归档:可调用,归档后:可调用)->object:
    '登记 sidechat 协议。打开时持留子会话，交一帧引用；已归档的地址不持留，交给归档回调收尾'
    def 打开(地址:object,选项:object):
        '一次打开。失败帧让页签正文显示原因'
        子标识=解析侧边会话地址(地址)
        if 子标识 is None:
            yield {'ok':False,'error':{
                'code':'gateway/bad-request',
                'message':'侧边会话地址无效：“'+str(地址)+'”',
                'details':{},
            }}
            return
        if 已归档(子标识):
            归档后(子标识)
            yield {'ok':False,'error':{
                'code':'session/not-found',
                'message':'这场侧边会话已经归档',
                'details':{'sessionId':子标识},
            }}
            return
        引用=上下文.sessions.retain(子标识,{'source':'sidechat','signal':None})
        try:
            yield {'ok':True,'value':{'address':地址,'reference':引用}}
        finally:
            引用.release()

    return 上下文.resources.登记({'protocol':'sidechat','open':打开})
