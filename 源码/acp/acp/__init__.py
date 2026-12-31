'''把 ACP 的 initialize、authenticate、newSession、prompt 接到本机智能体。桥创建会话，静止时拆除，同一会话同时只能有一条进行中提示。
'''
from __future__ import annotations
lazy import os,sys,threading,uuid
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.工具 import 聚合错误
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...模型后端.llm import 消息工具
lazy from ...模型后端.llm import 异常工具
lazy from ...内核.会话 import 会话标识
lazy from . import (
    内容,
    编解码,
    线路,
    更新,
    异常,
)
lazy from .内容 import 文本提示,资源链接提示,ACP内容工具
lazy from .线路 import 协议版本,NDJSON流,智能体侧连接,一次结果,初始化结果
lazy from .更新 import 桥接文本更新
lazy from .异常 import 请求错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

__all__=['包名','acp插件','acp配置']

包名='@deepseek-ai/dsh-acp'

class acp配置(BaseModel):
    'ACP 桥的默认路由与流开关。缺席表示按会话头或唯一可用者决定'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方:str|None=Field(None,alias='provider',description='默认模型提供方')
    模型:str|None=Field(None,alias='model',description='默认模型名')
    流:bool|None=Field(None,alias='stream',description='是否流式返回')

@数据类
class 进行中提示:
    '一条尚未结算的 prompt'
    结果:object
    消息标识:object
    回合:object=None
    已结束:bool=False
    结束种类:object=None

@数据类
class 会话记录:
    '桥接拥有的一个会话'
    智能体:object
    句柄:object
    进行中:object=None

@数据类
class 已校验会话:
    '校验会话参数读完字典后留下的字段'
    工作目录:str

class acp错误工具:
    '把细节收成 ACP 线路错误'

    @staticmethod
    def 非法参数(细节:str)->请求错误:
        '把非法参数细节保留在线路错误消息里'
        return 请求错误.非法参数(None,细节)

    @staticmethod
    def 内部错误(细节:str)->请求错误:
        '把失败回合细节保留为内部错误'
        return 请求错误.内部错误(None,细节)


class 自动化桥:
    '带 initialize、authenticate、newSession、prompt 的 ACP 智能体'
    def __init__(自身,上下文:上下文,配置值:acp配置):
        '记下上下文。提供方和模型只在这里从配置读出'
        自身.上下文=上下文
        自身.日志器=上下文.日志
        自身.智能体服务=上下文.agents
        自身.提供方=配置值.提供方
        自身.模型=配置值.模型
        自身.流=配置值.流
        自身.会话表={}
        自身.已拆除=False
        自身.连接=None
        自身.静止闸=一次结果()
        自身.静止锁=threading.Lock()
        自身.静止已开始=False

    def initialize(自身)->初始化结果:
        '单版本智能体'
        return 初始化结果(协议版本,'deepseek-harness-acp','0.0.1',False,False,False)

    def authenticate(自身):
        '空操作成功'
        return None

    def newSession(自身,参数:dict)->str:
        '以绝对路径作为主 cwd 创建新 agent，返回会话 id'
        自身.断言开放()
        工作目录=参数['cwd'] if 'cwd' in 参数 else None
        if not os.path.isabs(工作目录):
            raise acp错误工具.非法参数('cwd 必须是绝对路径：'+str(工作目录))
        额外=参数['additionalDirectories'] if 'additionalDirectories' in 参数 else None
        if 额外 is not None and len(额外)>0:
            raise acp错误工具.非法参数('不支持 additionalDirectories')
        if 'mcpServers' in 参数 and 参数['mcpServers'] is not None:
            服务清单=参数['mcpServers']
            if not isinstance(服务清单,list) or len(服务清单)>0:
                raise acp错误工具.非法参数('不支持 mcpServers')
        会话参数=已校验会话(工作目录)
        会话号=会话标识(str(uuid.uuid4()))
        选项={}
        if 自身.提供方 is not None:
            选项['provider']=自身.提供方
        if 自身.模型 is not None:
            选项['model']=自身.模型
        句柄=自身.智能体服务.创建({
            'sessionId':会话号,
            'meta':{'cwd':会话参数.工作目录},
            'agentOptions':选项,
        })
        if 自身.已拆除:
            句柄.拆除()
            raise acp错误工具.内部错误('session/new 期间连接已关闭')
        自身.会话表[会话号]=会话记录(句柄.智能体,句柄)
        return 会话号

    def prompt(自身,会话号:object,提示块:list)->object:
        '每个会话只允许一个正在处理的请求。阻塞到停止原因落定'
        自身.断言开放()
        标识=会话标识(会话号)
        记录=自身.会话表[标识] if 标识 in 自身.会话表 else None
        if 记录 is None:
            raise acp错误工具.非法参数('unknown session: '+str(会话号))
        if 记录.进行中 is not None:
            raise acp错误工具.非法参数('此会话已有正在进行的提示')
        有不受支持=False
        for 块 in 提示块:
            if not isinstance(块,文本提示) and not isinstance(块,资源链接提示):
                有不受支持=True
                break
        if 有不受支持:
            raise acp错误工具.非法参数('只支持 text 和 resource_link 提示内容')
        片段列表=[]
        for 块 in 提示块:
            if isinstance(块,文本提示):
                片段列表.append(块.文本)
            elif isinstance(块,资源链接提示):
                片段列表.append(ACP内容工具.资源链接文本(块))
        文本=''.join(片段列表)
        if len(文本.strip())==0:
            raise acp错误工具.非法参数('empty prompt')
        if 自身.上下文.agents.获取(记录.智能体.id) is not 记录.智能体:
            raise acp错误工具.内部错误('提示未能入队：智能体在桥之外已被拆除')
        消息=消息工具.创建用户消息({'content':[{'type':'text','text':文本}],'source':{'kind':'user'}})
        飞行=进行中提示(一次结果(),消息.id)
        记录.进行中=飞行
        try:
            记录.智能体.后续(消息)
        except BaseException as 错误:
            记录.进行中=None
            raise acp错误工具.内部错误('提示未能入队：'+str(错误))
        def 空闲结算():
            '关联回合记下结束原因后，把停止原因交给等待方'
            try:
                记录.智能体.等到空闲()
            except BaseException as 错误:
                自身.日志器.警告('acp：等待空闲失败：'+str(错误))
            if 记录.进行中 is not 飞行:
                return
            记录.进行中=None
            if not 飞行.已结束:
                飞行.结果.解决('cancelled')
                return
            种类=飞行.结束种类
            if 种类=='completed':
                停止原因='end_turn'
            elif 种类=='max-tokens':
                停止原因='max_tokens'
            elif 种类=='aborted':
                停止原因='end_turn'
            elif 种类=='interrupted':
                停止原因='cancelled'
            elif 种类=='blocked' or 种类=='error':
                停止原因='end_turn'
            else:
                停止原因='end_turn'
            飞行.结果.解决(停止原因)
        threading.Thread(target=空闲结算, daemon=True).start()
        return 飞行.结果.等待()

    def 断言开放(自身):
        '已拆除则内部错误'
        if 自身.已拆除:
            raise acp错误工具.内部错误('ACP 桥已被拆除')

    def 拥有记录(自身,智能体:object)->会话记录|None:
        '同 id 冒充者一律拒绝'
        标识=智能体.session.id
        记录=自身.会话表[标识] if 标识 in 自身.会话表 else None
        if 记录 is not None and 记录.智能体 is 智能体:
            return 记录
        return None

    def 结算提示(自身,记录:会话记录,原因:object):
        '无进行中提示则忽略'
        飞行=记录.进行中
        if 飞行 is None:
            return
        记录.进行中=None
        飞行.结果.解决(原因)

    def 通知文本(自身,会话标识:str,文本:str):
        '不让已断开的客户端把智能体回合打失败'
        try:
            自身.连接.发送会话更新(会话标识,桥接文本更新(文本))
        except BaseException as 错误:
            自身.日志器.警告('acp: session/update failed: '+str(错误))

    def 会话事件(自身,派发对象:object,会话:会话,事件:会话事件):
        '只发出已提交的助手文本'
        #不是这座桥持有的会话就不管
        标识=会话.id
        记录=自身.会话表[标识] if 标识 in 自身.会话表 else None
        if 记录 is None or 记录.智能体.session is not 会话:
            return

        #已提交的助手文本和图像才通知客户端
        类型=事件.类型
        数据=事件.数据
        try:
            if 类型=='assistant/message' and isinstance(数据,dict) and 'message' in 数据:
                消息=数据['message']
                原始内容=消息['content'] if isinstance(消息,dict) and 'content' in 消息 else None
                if not isinstance(原始内容,list):
                    原始内容=[]
                for 块 in 原始内容:
                    if not isinstance(块,dict):
                        continue
                    块类型=块['type'] if 'type' in 块 else None
                    if 块类型=='text':
                        文本=块['text'] if 'text' in 块 else None
                        if isinstance(文本,str) and len(文本)>0:
                            自身.通知文本(记录.智能体.session.id,文本)
                    elif 块类型=='image':
                        附件=块['attachment'] if 'attachment' in 块 else None
                        附件号=附件['attachmentId'] if isinstance(附件,dict) and 'attachmentId' in 附件 else None
                        自身.通知文本(记录.智能体.session.id,'[image attachment '+str(附件号)+']')
        finally:
            #同一回合结束时，错误拒绝 prompt，其余记下结束种类
            飞行=记录.进行中
            回合=数据['turn'] if isinstance(数据,dict) and 'turn' in 数据 else None
            if 飞行 is not None and 类型=='turn/end' and 飞行.回合==回合:
                原因=数据['reason'] if isinstance(数据,dict) and 'reason' in 数据 else None
                种类=原因['kind'] if isinstance(原因,dict) and 'kind' in 原因 else None
                if 种类=='error':
                    记录.进行中=None
                    错=原因['error'] if isinstance(原因,dict) and 'error' in 原因 else None
                    if isinstance(错,dict) and 'message' in 错:
                        文案=str(错['message'])
                    else:
                        文案=str(错)
                    飞行.结果.拒绝(acp错误工具.内部错误('turn failed: '+文案))
                else:
                    飞行.已结束=True
                    飞行.结束种类=种类

    def 收件箱认领(自身,派发对象:object,载荷:dict):
        '同一消息则记下回合'
        记录=自身.拥有记录(载荷['agent'] if 'agent' in 载荷 else None)
        飞行=None if 记录 is None else 记录.进行中
        消息=载荷['message'] if 'message' in 载荷 else None
        消息号=None if 消息 is None else 消息.id
        if 飞行 is not None and 飞行.消息标识==消息号:
            飞行.回合=载荷['turn'] if 'turn' in 载荷 else None

    def 智能体错误(自身,派发对象:object,载荷:dict):
        '其他回合的错误仍拒绝 prompt'
        记录=自身.拥有记录(载荷['agent'] if 'agent' in 载荷 else None)
        飞行=None if 记录 is None else 记录.进行中
        回合=载荷['turn'] if 'turn' in 载荷 else None
        if 记录 is None or 飞行 is None or 飞行.回合==回合:
            return
        记录.进行中=None
        错误=载荷['error'] if 'error' in 载荷 else None
        飞行.结果.拒绝(acp错误工具.内部错误('turn failed: '+异常工具.错误链(错误)))

    def 审批请求(自身,派发对象:object,请求:dict,下一步:可调用)->object:
        '只提供一次性选项。阻塞到客户端答复'
        调用标识=请求['callId'] if 'callId' in 请求 else None
        记录=自身.拥有记录(请求['agent'] if 'agent' in 请求 else None)
        if 记录 is None or 调用标识 is None:
            return 下一步()
        结局=自身.连接.请求许可(记录.智能体.session.id,调用标识)
        if 结局.已取消:
            return 'cancelled'
        if 结局.选项标识=='allow-once':
            return 'allowed-once'
        return 'rejected'

    def 静止(自身):
        '客户端断开与卸载共用同一次清理'
        #断开和卸载只跑一次；后来的调用等同一次清理结束
        with 自身.静止锁:
            if 自身.静止已开始:
                跟随=True
            else:
                自身.静止已开始=True
                自身.已拆除=True
                跟随=False
        if 跟随:
            自身.静止闸.等待()
            return

        #取消进行中的提示，再排空可续跑的子智能体
        try:
            记录列表=list(自身.会话表.values())
            自身.会话表.clear()
            for 记录 in 记录列表:
                自身.结算提示(记录,'cancelled')
            子智能体=自身.上下文.获取服务('subagents')
            if 子智能体 is not None:
                try:
                    子智能体.排空可续运行后代([记录.智能体 for 记录 in 记录列表])
                except BaseException as 错误:
                    自身.日志器.警告('acp：可继续子智能体的拆除失败：'+str(错误))

            #拆除句柄。有失败就聚合成一次错误
            失败列表=[]
            for 记录 in 记录列表:
                try:
                    记录.句柄.拆除()
                except BaseException as 错误:
                    失败列表.append(错误)
            if len(失败列表)>0:
                细节='; '.join(异常工具.错误链(失败) for 失败 in 失败列表)
                raise 聚合错误(失败列表,'ACP 智能体拆除失败，共 '+str(len(失败列表))+' 个会话：'+细节)
            自身.静止闸.解决(None)
        except BaseException as 错误:
            自身.静止闸.拒绝(错误)
            raise

    def 接上(自身,连接:智能体侧连接)->自动化桥:
        '记下连接。本对象就是智能体'
        自身.连接=连接
        return 自身

    def 启动(自身):
        '挂上监听、打开线路，并在纤程上登记拆除'
        自身.上下文.监听('session/event',自身.会话事件)
        自身.上下文.监听('agent/inbox/claimed',自身.收件箱认领)
        自身.上下文.监听('agent/error',自身.智能体错误)
        自身.上下文.监听('approval/request',自身.审批请求)
        流=自身.流 if 自身.流 is not None else NDJSON流(sys.stdout,sys.stdin)
        自身.连接=智能体侧连接(自身.接上,流)
        def 连接关闭后():
            '连接落定后拆除会话'
            try:
                自身.连接.已关闭.等待()
            except BaseException as 错误:
                自身.日志器.警告('acp：连接因错误关闭：'+str(错误))
            try:
                自身.静止()
            except BaseException as 错误:
                自身.日志器.警告('acp: connection-close teardown failed: '+str(错误))
        threading.Thread(target=连接关闭后, daemon=True).start()
        def 生命周期()->可调用:
            '返回拆除函数'
            def 拆除():
                '跑同一次静止'
                自身.静止()
            return 拆除
        自身.上下文.副作用(生命周期,'acp.connection')

class acp插件:
    '挂载仅自动化 ACP 服务器'
    依赖=['agents']
    Config=acp配置

    def __init__(自身,上下文:上下文,配置值:acp配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        自动化桥(自身.上下文,自身.配置值).启动()

default=acp插件
