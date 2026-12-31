'''人写的会话评语追加成 feedback/record，命令和远程服务都走这里。正文和类别都可以缺席，都缺席也记一条。
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from ...身份.匿名用户id import 匿名用户id工具
lazy from ...交互.命令 import 命令定义标识工具,命令成功结果,命令失败结果,命令输入
lazy from .类型 import 反馈记录,反馈类别表
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话
    from ...交互.命令 import 命令调用

__all__=['反馈命令插件','用法','反馈类别表','反馈记录','会话反馈服务']

用法='用法：/feedback <正文>'
_未写=sentinel('_未写')#失败回执才带会话标识；成功不写这个字段

@数据类(frozen=True)
class 记录回执:
    'record 的返回。失败时带会话标识'
    成功:bool
    会话标识:object=_未写

    def 成字典(自身)->dict:
        '调用方按 ok、error.code、value.recorded 读'
        if 自身.成功:
            return {'ok':True,'value':{'recorded':True}}
        return {'ok':False,'error':{'code':'session-not-found','sessionId':自身.会话标识}}

class 反馈记录工具:
    '把一条人写的会话评语追加进会话日志'

    @staticmethod
    def 记录反馈(会话:会话,记录:反馈记录):
        '空白正文记为缺席。正文和类别都缺席也记一条，表示人要求回看这次会话'
        正文='' if 记录.正文 is None else 记录.正文.strip()
        载荷={}
        if 正文!='':
            载荷['text']=正文
        if 记录.类别 is not None:
            载荷['category']=记录.类别
        会话.追加('feedback/record',载荷)


class 会话反馈服务(服务):
    '产品面通过它记录会话级评语'
    依赖=['sessions']
    def __init__(自身,上下文:上下文):
        '以 sessionFeedback 名安装'
        super().__init__(上下文,'sessionFeedback')

    def record(自身,请求:dict)->dict:
        '线上请求是字典。没有在线会话时不写日志'
        会话标识=请求['sessionId']
        会话=自身.ctx.sessions.获取(会话标识)
        if 会话 is None:
            return 记录回执(False,会话标识).成字典()
        正文=请求['text'] if 'text' in 请求 else None
        类别=请求['category'] if 'category' in 请求 else None
        反馈记录工具.记录反馈(会话,反馈记录(正文,类别))
        return 记录回执(True).成字典()

class 反馈命令插件:
    '注册 /feedback，并挂上 sessionFeedback'
    依赖=['commands']

    def __init__(自身,上下文:上下文,配置值:object|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.启动插件(会话反馈服务)
        def 执行反馈命令(调用:命令调用)->命令成功结果|命令失败结果:
            '没有非空白正文则返回用法错误，且不写日志'
            原文=调用.原文
            if 原文.strip()=='':
                return 命令失败结果(f'反馈正文必填。{用法}')
            会话=调用.智能体.session
            反馈记录工具.记录反馈(会话,反馈记录(原文))
            匿名用户=匿名用户id工具.获取或创建匿名用户id()
            return 命令成功结果(f'已记录会话 {会话.id} 的反馈\n匿名用户：{匿名用户}。')
        上下文.commands.登记(
            名称='feedback',
            说明='记录关于此会话的反馈',
            处理=执行反馈命令,
            定义标识=命令定义标识工具.命令定义标识('@deepseek-ai/dsh-command-feedback'),
            输入=命令输入('<text>'),
            记录输入=False,
        )

default=反馈命令插件