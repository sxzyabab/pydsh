'单次打开的请求回合所用的浏览器时区推导与面向模型的策略文本。结果只有唯一、混合、缺失三种'
import re
from dataclasses import dataclass
from zoneinfo import ZoneInfo as 区时,ZoneInfoNotFoundError as 时区未找到
from ...基础设施.通用工具 import 紧凑json编码


区域时区形态=re.compile(r'^[A-Za-z][A-Za-z0-9_+.-]*(?:/[A-Za-z0-9_+.-]+)+\Z',re.ASCII)

@dataclass
class 唯一浏览器时区:
    '这一回合的用户消息只有一个规范浏览器时区'
    时区:str

@dataclass
class 混合浏览器时区:
    '这一回合的用户消息有多个互异的规范浏览器时区'
    时区列表:list

@dataclass
class 缺失浏览器时区:
    '这一回合的用户消息没有浏览器时区'

def 推导浏览器时区上下文(消息列表):
    '从本回合用户消息的 source 读出唯一、混合或缺失的浏览器时区'
    时区表=[]
    #只收带 rpcId 的用户消息里的 clientTimeZone，并要求已是规范 IANA 名
    for 消息 in 消息列表:
        if 'source' not in 消息:
            continue
        来源=消息['source']
        if not isinstance(来源,dict):
            continue
        if 来源['kind']!='user':
            continue
        if 'rpcId' not in 来源 or not isinstance(来源['rpcId'],str):
            continue
        if 'clientTimeZone' not in 来源 or not isinstance(来源['clientTimeZone'],str):
            continue
        声明时区=来源['clientTimeZone']
        if 声明时区!='UTC' and 区域时区形态.fullmatch(声明时区) is None:
            raise TypeError('浏览器时区必须是规范的 UTC 或 IANA Area/Location：'+紧凑json编码(声明时区))
        try:
            规范=区时(声明时区).key
        except (时区未找到,ValueError,KeyError) as 错误:
            raise TypeError('不支持该浏览器时区：'+紧凑json编码(声明时区)) from 错误
        if 规范!=声明时区:
            raise TypeError('浏览器时区必须是规范形式：'+紧凑json编码(声明时区))
        时区表.append(声明时区)
    时区列表=sorted(set(时区表))
    if len(时区列表)==0:
        return 缺失浏览器时区()
    if len(时区列表)==1:
        return 唯一浏览器时区(时区列表[0])
    return 混合浏览器时区(时区列表)

def 渲染浏览器时区上下文(上下文):
    '模型看到的那一行浏览器时区策略'
    if isinstance(上下文,唯一浏览器时区):
        return ('本次请求的浏览器时区：'+上下文.时区+'。'
            +'未另行标明的日期和时间按此时区理解。')
    if isinstance(上下文,混合浏览器时区):
        return ('本次请求的浏览器时区：混合 '+紧凑json编码(上下文.时区列表)+'。'
            +'未另行标明的日期和时间请向用户确认。')
    if isinstance(上下文,缺失浏览器时区):
        return ('本次请求的浏览器时区：不可用。'
            +'未另行标明的日期和时间请向用户确认。')
    raise ValueError('时区上下文类型不认识：'+repr(上下文))
