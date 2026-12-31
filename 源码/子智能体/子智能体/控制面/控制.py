'''浏览器面子智能体提示与打断请求校验。

线协议码只在这里出现：按领域类型映射成原来的 gateway/* 与 subagent/*，
抛出的是带 isDSHRemoteError 的远程错误，网关才能把码交到线上。'''
from __future__ import annotations
lazy from ....类型化远程调用.协议 import 远程错误 as 线远程错误
lazy from ....附件.附件 import 附件错误
lazy from ..异常 import (
    子智能体中止错误,子智能体不支持图片,子智能体不可恢复,子智能体无权,
    子智能体暂不可投递,
)

__all__=['校验控制请求','拒绝提示']

def 校验控制请求(方法:str,载荷:object):
    '比品牌字符串编解码更严的载荷检查。失败是线协议上的 gateway/bad-request'
    if not isinstance(载荷,dict):
        raise 线远程错误('gateway/bad-request',方法+' 的载荷非法',{})
    if 方法=='subagent.prompt':
        要有=('parentSessionId','childSessionId','mode','delivery')
    else:
        要有=('parentSessionId','childSessionId','mode')
    问题=[]
    for 字段名 in 要有:
        值=载荷[字段名] if 字段名 in 载荷 else None
        if 字段名=='parentSessionId' or 字段名=='childSessionId':
            if not isinstance(值,str) or len(值)==0:
                问题.append({'path':[字段名],'message':'必须是非空字符串'})
        elif 字段名=='mode':
            if 值!='continuable':
                问题.append({'path':['mode'],'message':'expected continuable'})
        elif 字段名=='delivery':
            if 值!='queue' and 值!='steer':
                问题.append({'path':['delivery'],'message':'应为 queue 或 steer'})
    if len(问题)>0:
        raise 线远程错误('gateway/bad-request',方法+' 的载荷非法',{})

def 拒绝提示(错误:object,信号:object):
    '拒绝一次续跑提示，不暴露提供方细节。始终抛线远程错误'
    if isinstance(错误,子智能体中止错误):
        raise 线远程错误('gateway/cancelled','子智能体提示已取消',{},错误)
    if isinstance(错误,(附件错误,子智能体不支持图片)):
        raise 线远程错误('subagent/attachment-invalid',str(错误),{},错误)
    if isinstance(错误,子智能体不可恢复):
        raise 线远程错误('subagent/not-resumable','子智能体不能恢复',{},错误)
    if isinstance(错误,子智能体无权):
        raise 线远程错误('subagent/unauthorized','子智能体不属于这个父体',{},错误)
    if isinstance(错误,子智能体暂不可投递):
        raise 线远程错误('subagent/delivery-unavailable','子智能体后续消息暂时不可用',{},错误)
    raise 线远程错误('gateway/internal','子智能体提示失败',{},错误)
