'已监视变更请求的轮询间隔，以及提供方失败按调用方处置分成的种类'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from . import 轮询间隔
__all__=[
    '下次轮询延迟','托管失败','托管要登录','托管过大','托管已变',
    '托管找不到','托管不支持','托管不可用','托管未定','托管被拒',
    '失败码','成失败字典','成结果','对外',
]

class 托管失败:
    '''提供方没有完成这次读或写。

    子类按调用方下一步怎么处理来分。这里没有码：
    交给会话、界面或评审结果时才由 成失败字典 写出 code'''
    def __init__(自身,消息:str):
        '消息写明这一次为什么没有完成'
        自身.消息=消息

class 托管要登录(托管失败):
    '凭据不被接受。读取方应引导登录；写入结果里记成确定拒绝'

class 托管过大(托管失败):
    '结果超过上限。调用方应缩小范围，或把一批拆开再读'

class 托管已变(托管失败):
    '目标在读取之后变了。调用方应重读，不要把这次写当作已经完成'

class 托管找不到(托管失败):
    '点名的对象不存在。调用方按缺席处理，不要当成传输故障再试'

class 托管不支持(托管失败):
    '这个提供方没有这项能力'

class 托管不可用(托管失败):
    '传输、配置或响应暂时不可用。调用方可稍后重试'

class 托管未定(托管失败):
    '写出去之后结果不确定。调用方不得把它当成确定失败去回滚或重试'

class 托管被拒(托管失败):
    '请求被确定拒绝。改请求或放弃，不要原样重试'

_失败码表=(
    (托管要登录,'unauthenticated'),
    (托管过大,'too-large'),
    (托管已变,'stale'),
    (托管找不到,'not-found'),
    (托管不支持,'unsupported'),
    (托管不可用,'unavailable'),
    (托管未定,'unknown'),
    (托管被拒,'failed'),
)

def 失败码(失败:托管失败)->str:
    '''把失败种类映射成会话和界面仍在读的码。

    没登记的种类当场 KeyError，新增种类必须同时决定它的线上身份'''
    for 类型,码 in _失败码表:
        if isinstance(失败,类型):
            return 码
    raise KeyError('没有登记代码托管失败种类：'+type(失败).__name__)

def 成失败字典(失败:托管失败)->dict:
    '边界上的 code 与 message。码来自种类，消息沿用写好的那句'
    return {'code':失败码(失败),'message':失败.消息}

def 成结果(失败:托管失败)->dict:
    '评审或写入的失败结果。ok 为假，code 与 message 是线上字段'
    字典=成失败字典(失败)
    return {'ok':False,'code':字典['code'],'message':字典['message']}

def 对外(值:object)->object:
    '没有进程内读者的提供方结果，失败写成原来的 code 与 message'
    if isinstance(值,托管失败):
        return 成失败字典(值)
    return 值

def 下次轮询延迟(结果:object,失败次数:int,间隔:轮询间隔)->int|None:
    '选择下一次轮询前的毫秒数，停止时返回 None'
    if isinstance(结果,托管失败):#这一次是失败
        return min(间隔.最大退避毫秒,间隔.活跃间隔毫秒*(2**失败次数))
    if 结果['state']=='merged':#合并后不再轮询
        return None
    if 结果['state']=='closed':#关闭后仍看会不会重开
        return 间隔.空闲间隔毫秒
    if 结果['checksRollup']=='pending' or 结果['mergeability']=='unknown':#还在变
        return 间隔.活跃间隔毫秒
    return 间隔.空闲间隔毫秒#已经安定
