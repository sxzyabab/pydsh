"""网络钩子运行时。规则是受信任的程序化处理，投递是线协议 dict。
规则抛出的失败只写日志，不影响同一投递的其余规则。
"""
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类, field as 字段
lazy from ...依赖.cordis import 服务
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from ...模型后端.llm import 异常工具
lazy from ...工具.值 import json值工具
lazy import os,uuid
lazy from .标识构造 import 网络钩子规则标识
lazy from .会话 import 已解析请求,请求字段工具,回滚工具
lazy from .异常 import 网络钩子错误,会话错误
lazy from ...内核.会话 import 会话标识
lazy from ...模型后端.llm import 消息工具

__all__=['包名','网络钩子插件','网络钩子错误','网络钩子规则标识']

包名='@deepseek-ai/dsh-webhook'


@数据类(eq=False)
class 规则登记:
    '一条已登记规则及其在飞调用'
    规则:dict
    在飞:set=字段(default_factory=set)
    正在拆除:bool=False

class 网络钩子插件(服务):
    '按种类分发投递的规则运行时，注册为 webhookRuntime'
    依赖=['agents','agentDefaultModel','agentPresets','permissionPresets','sessionTitle','workspaceRegistry']

    def __init__(自身,上下文:上下文):
        '安装 webhookRuntime 服务'
        super().__init__(上下文,'webhookRuntime')
        自身._规则={}
        自身._自身上下文=上下文
        自身._正在关闭=False

        def 生命周期拆除():
            '关闭时摘掉全部规则，此后不再接受登记与投递'
            自身._正在关闭=True
            自身._等待全部规则拆除()

        上下文.副作用(生命周期拆除,'webhookRuntime.lifecycle()')

    def _等待全部规则拆除(自身):
        '摘掉全部规则登记'
        for 登记 in list(自身._规则.values()):
            自身._拆除登记(登记)

    def 登记(自身,规则:dict)->可调用:
        '登记一条受信任的程序化规则，返回拆除本条登记的拆除器。规则为 dict'
        #关闭中、空 id、空 kind 或没有 run 都拒绝
        if 自身._正在关闭:
            raise 网络钩子错误('webhook 运行时正在关闭')
        规则号=规则['id']
        if (not isinstance(规则号,str)) or 规则号.strip()=='':
            raise TypeError('webhook 规则 id 必须是非空字符串')
        种类=规则['kind']
        if (not isinstance(种类,str)) or 种类.strip()=='':
            raise TypeError(f'webhook 规则 "{规则号}" 的 kind 必须是非空字符串')
        if not callable(规则['run']):
            raise TypeError(f'webhook 规则 "{规则号}" 需要 run()')
        登记=规则登记(规则)

        #副作用里写入规则表；对外拆除可以重复调用
        def 挂上()->可调用:
            '写入规则表，拆除时摘掉'
            if 自身._正在关闭:
                raise 网络钩子错误('webhook 运行时正在关闭')
            if 规则号 in 自身._规则:
                raise 网络钩子错误(f'webhook 规则 "{规则号}" 已登记')
            自身._规则[规则号]=登记

            def 拆除():
                '摘掉本条登记'
                自身._拆除登记(登记)

            return 拆除

        自身.ctx.副作用(挂上,f'webhookRuntime.register({规则号})')

        def 对外拆除():
            '摘掉本条登记。重复调用无副作用'
            自身._拆除登记(登记)

        return 对外拆除

    def 分发(自身,投递:dict):
        '按种类跑匹配的规则。规则在本调用里跑完，不是转到后台'
        if 自身._正在关闭:
            raise 网络钩子错误('webhook 运行时正在关闭')
        for 字段名 in ('kind','source','deliveryId'):
            if 字段名 not in 投递:
                raise TypeError(f'webhook 投递 {字段名} 必须是非空字符串')
            字段文本=投递[字段名]
            if (not isinstance(字段文本,str)) or 字段文本.strip()=='':
                raise TypeError(f'webhook 投递 {字段名} 必须是非空字符串')
        if 'receivedAt' not in 投递:
            raise TypeError('webhook 投递 receivedAt 必须是非负整数')
        收到于=投递['receivedAt']
        if isinstance(收到于,bool) or (not isinstance(收到于,int)) or 收到于<0:#bool 是 int 子类，先排除
            raise TypeError('webhook 投递 receivedAt 必须是非负整数')
        try:
            快照=json值工具.快照json值(投递)
        except ValueError:
            raise TypeError('webhook 投递必须是无损 JSON') from None
        for 登记 in list(自身._规则.values()):
            if 登记.正在拆除 or 登记.规则['kind']!=快照['kind']:
                continue
            自身._启动调用(登记,快照)

    def _启动调用(自身,登记:规则登记,投递:dict):
        '跑一次规则调用。失败只记日志，规则自己决定要不要建会话'
        跟踪=object()
        登记.在飞.add(跟踪)
        try:
            请求=登记.规则['run'](投递)
            if 请求 is None:
                return
            上下文=自身._自身上下文
            规则号=登记.规则['id']
            输入=请求
            if 输入 is None or not isinstance(输入,dict):
                raise TypeError('webhook 规则结果必须是 null 或会话请求对象')
            工作区路径=请求字段工具.读取必填字符串(输入,'workspacePath')
            if not os.path.isabs(工作区路径):
                raise TypeError(f'webhook 会话请求的 workspacePath 必须是绝对路径，实际为 {repr(工作区路径)}')
            标题=请求字段工具.读取必填字符串(输入,'title')
            提示=请求字段工具.读取必填字符串(输入,'prompt')
            智能体预设=请求字段工具.读取必填字符串(输入,'agentPreset')
            权限预设=请求字段工具.读取必填字符串(输入,'permissionPreset')
            模型=输入['model'] if 'model' in 输入 else None
            if 模型 is not None and (not isinstance(模型,dict)):
                raise TypeError('webhook 会话请求的 model 必须是对象')
            if 模型 is None:
                当前选择=上下文.agentDefaultModel.当前选择()
                智能体选项={'provider':当前选择.提供方,'model':当前选择.模型}
                模型选择=当前选择.转字典()
            else:
                提供方=请求字段工具.读取必填字符串(模型,'provider')
                模型号=请求字段工具.读取必填字符串(模型,'model')
                最大token=模型['maxTokens'] if 'maxTokens' in 模型 else None
                if 最大token is not None and (isinstance(最大token,bool) or (not isinstance(最大token,int)) or 最大token<=0):
                    raise TypeError('webhook 会话请求的 model.maxTokens 必须是正整数')
                智能体选项={'provider':提供方,'model':模型号}
                if 最大token is not None:
                    智能体选项['maxTokens']=最大token
                模型选择={'provider':提供方,'model':模型号}
            解析后请求=已解析请求(工作区路径,标题,提示,智能体预设,权限预设,模型选择,智能体选项)
            上下文.permissionPresets.解析(解析后请求.permissionPreset)
            预设=上下文.agentPresets.解析(解析后请求.agentPreset)
            if 预设.损坏说明 is not None:
                raise 会话错误('智能体预设 "'+str(预设.标识)+'" 不可用：'+预设.损坏说明)
            租约=上下文.agentPresets.取得作用域(预设.标识)#从解析到装进智能体之间钉住这一版，别被别人退役掉
            try:
                工作区=上下文.workspaceRegistry.创建(解析后请求.workspacePath)
                会话号=会话标识(f'webhook-{uuid.uuid4()}')

                def 安装预设(智能体上下文:object):
                    'setup 回调：挂载预设并安装模型选择'
                    上下文.agentPresets.挂载(智能体上下文,预设.标识)
                    选择=解析后请求.modelSelection

                    def 请求钩子(派发对象:object,载荷:object,下一步:可调用)->object:
                        '首条请求前覆盖 provider/model；路由已变则不覆盖'
                        下游结果=下一步(载荷)
                        智能体=载荷.get('agent') if isinstance(载荷,dict) else None
                        if 智能体 is None:
                            raise 会话错误('webhook 会话准备在 agent/request 上没有智能体')
                        if 智能体.session.requestHeader() is not None:
                            return 下游结果
                        if 'provider' not in 下游结果 or 'model' not in 下游结果 or 下游结果['provider']!=选择['provider'] or 下游结果['model']!=选择['model']:
                            return 下游结果
                        下一=dict(下游结果)
                        下一.pop('reasoningEffort',None)#去掉继承的推理力度
                        if 'reasoningEffort' in 选择 and 选择['reasoningEffort'] is not None:
                            下一['reasoningEffort']=选择['reasoningEffort']
                        return 下一
                    智能体上下文.监听('agent/request',请求钩子)

                句柄=上下文.agents.创建({
                    'sessionId':会话号,
                    'meta':{'cwd':工作区.路径,'agentPreset':预设.标识},
                    'agentOptions':解析后请求.agentOptions,
                    'setup':安装预设,
                })
                已附着=False
                try:
                    工作区.挂接会话(会话号)
                    已附着=True
                    上下文.permissionPresets.设(句柄.智能体.session,解析后请求.permissionPreset)
                    上下文.sessionTitle.重命名(句柄.智能体.session,解析后请求.title)
                    句柄.智能体.后续(消息工具.创建用户消息({
                        'content':[{'type':'text','text':解析后请求.prompt}],
                        'source':{
                            'kind':'webhook',
                            'provider':投递['kind'],
                            'source':投递['source'],
                            'deliveryId':投递['deliveryId'],
                            'ruleId':规则号,
                            'form':'notice',
                            'summary':f"{投递['kind']} webhook handled by {规则号}",
                        },
                    }))
                except (会话错误,TypeError,OSError) as 错误:
                    if 已附着:
                        try:
                            工作区.卸下会话(会话号)
                        except (会话错误,TypeError,OSError) as 回滚错误:
                            回滚工具.报告回滚失败(上下文,f'拆开会话 "{会话号}" 的工作区',回滚错误)
                    try:
                        句柄.拆除()
                    except (会话错误,TypeError,OSError) as 回滚错误:
                        回滚工具.报告回滚失败(上下文,f'拆除会话 "{会话号}" 的智能体',回滚错误)
                    raise 错误
            finally:
                租约.拆除()
        except 网络钩子错误 as 错误:
            自身._自身上下文.日志.警告(调用前缀工具.调用前缀(投递,登记.规则['id'])+f' 失败：{异常工具.错误链(错误)}')
        except TypeError as 错误:
            自身._自身上下文.日志.警告(调用前缀工具.调用前缀(投递,登记.规则['id'])+f' 失败：{异常工具.错误链(错误)}')
        finally:
            登记.在飞.discard(跟踪)

    def _拆除登记(自身,登记:规则登记):
        '先把规则摘出名册，再放掉在飞的跟踪标记'
        if 登记.正在拆除:
            return
        登记.正在拆除=True
        自身._规则.pop(登记.规则['id'],None)
        登记.在飞.clear()

class 调用前缀工具:
    'webhook 规则失败日志的定位前缀'
    @staticmethod
    def 调用前缀(投递:dict,规则号:str)->str:
        '失败日志的定位前缀'
        return (f"webhook: provider={投递['kind']!r} source={投递['source']!r} "
            f"delivery={投递['deliveryId']!r} rule={规则号!r}")

default=网络钩子插件
