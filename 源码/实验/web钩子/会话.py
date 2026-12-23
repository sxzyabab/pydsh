'按已结算的 webhook 规则结果，在工作区侧创建会话'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os,uuid#绝对路径与会话 id
if 仅类型检查:
    from ...依赖.cordis import 上下文
from dataclasses import dataclass as 数据类
from ...内核.会话 import 会话标识#会话 id 品牌
from ...模型后端.llm import 消息工具#用户消息
from ...模型后端.llm import 异常工具#错误链
from .异常 import 会话错误#会话创建失败

@数据类(frozen=True)
class 已解析请求:
    '校验过的创建参数。模型选择和智能体选项仍按内核原键交出'
    workspacePath:str
    title:str
    prompt:str
    agentPreset:str
    permissionPreset:str
    modelSelection:dict
    agentOptions:dict

def 读取必填字符串(记录:dict,字段:str)->str:
    '从规则结果读一个非空字符串字段。记录为 dict'
    if 字段 not in 记录:
        raise TypeError(f'webhook 会话请求的 {字段} 必须是非空字符串')
    字段文本=记录[字段]
    if (not isinstance(字段文本,str)) or 字段文本.strip()=='':
        raise TypeError(f'webhook 会话请求的 {字段} 必须是非空字符串')
    return 字段文本

def 解析请求(上下文:上下文,输入:object)->已解析请求:
    """快照并校验同进程规则结果，再跨调用边界使用。
    输入为 dict
    """
    #工作区必须是绝对路径，标题和预设都要非空字符串
    if 输入 is None or not isinstance(输入,dict):
        raise TypeError('webhook 规则结果必须是 null 或会话请求对象')
    工作区路径=读取必填字符串(输入,'workspacePath')
    if not os.path.isabs(工作区路径):
        raise TypeError(f'webhook 会话请求的 workspacePath 必须是绝对路径，实际为 {repr(工作区路径)}')
    标题=读取必填字符串(输入,'title')
    提示=读取必填字符串(输入,'prompt')
    智能体预设=读取必填字符串(输入,'agentPreset')
    权限预设=读取必填字符串(输入,'permissionPreset')
    #没写模型就用当前默认；写了就校验 provider 和 maxTokens
    模型=输入['model'] if 'model' in 输入 else None
    if 模型 is not None and (not isinstance(模型,dict)):
        raise TypeError('webhook 会话请求的 model 必须是对象')
    if 模型 is None:
        当前选择=上下文.agentDefaultModel.当前选择()
        智能体选项={'provider':当前选择.提供方,'model':当前选择.模型}
        模型选择=当前选择.转字典()
    else:
        提供方=读取必填字符串(模型,'provider')
        模型号=读取必填字符串(模型,'model')
        最大token=模型['maxTokens'] if 'maxTokens' in 模型 else None
        if 最大token is not None and (isinstance(最大token,bool) or (not isinstance(最大token,int)) or 最大token<=0):
            raise TypeError('webhook 会话请求的 model.maxTokens 必须是正整数')
        智能体选项={'provider':提供方,'model':模型号}
        if 最大token is not None:
            智能体选项['maxTokens']=最大token
        模型选择={'provider':提供方,'model':模型号}
    return 已解析请求(工作区路径,标题,提示,智能体预设,权限预设,模型选择,智能体选项)

def 报告回滚失败(上下文:上下文,主题:str,错误:BaseException):
    '记录回滚失败，不替换原始失败'
    上下文.日志.警告(f'webhook：{主题} 回滚失败：{异常工具.错误链(错误)}')

def 安装初始模型选择(智能体上下文:object,选择:dict):
    """在首次耐久请求头出现前应用创建时选择。
    选择为 dict
    """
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

def 创建网络钩子会话(上下文:上下文,投递:dict,规则号:str,请求:object):
    """创建、附着、命名、配置并提示一条普通根会话。
    投递为 dict
    """
    解析后请求=解析请求(上下文,请求)
    上下文.permissionPresets.解析(解析后请求.permissionPreset)
    预设=上下文.agentPresets.解析(解析后请求.agentPreset)
    if 预设.损坏说明 is not None:
        raise 会话错误('智能体预设 "'+str(预设.标识)+'" 不可用：'+预设.损坏说明)
    租约=上下文.agentPresets.取得作用域(预设.标识)#从解析到装进智能体之间钉住这一版，别被别人退役掉
    try:
        return _创建并附着(上下文,投递,规则号,解析后请求,预设)
    finally:
        租约.拆除()

def _创建并附着(上下文:上下文,投递:dict,规则号:str,解析后请求:已解析请求,预设:object):
    '工作区、会话与提示的全过程。失败时按已完成的步骤逐级回滚'
    #先建工作区和智能体
    工作区=上下文.workspaceRegistry.创建(解析后请求.workspacePath)
    会话号=会话标识(f'webhook-{uuid.uuid4()}')

    def 安装预设(智能体上下文:object):
        'setup 回调：挂载预设并安装模型选择'
        安装预设与模型(上下文,智能体上下文,预设.标识,解析后请求.modelSelection)

    句柄=上下文.agents.创建({
        'sessionId':会话号,
        'meta':{'cwd':工作区.路径,'agentPreset':预设.标识},
        'agentOptions':解析后请求.agentOptions,
        'setup':安装预设,
    })
    #挂上工作区、权限、标题和提示；失败按已做的步骤回滚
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
                报告回滚失败(上下文,f'拆开会话 "{会话号}" 的工作区',回滚错误)
        try:
            句柄.拆除()
        except (会话错误,TypeError,OSError) as 回滚错误:
            报告回滚失败(上下文,f'拆除会话 "{会话号}" 的智能体',回滚错误)
        raise 错误

def 安装预设与模型(上下文:上下文,智能体上下文:object,预设号:object,模型选择:dict):
    '挂载智能体预设并安装初始模型选择'
    上下文.agentPresets.挂载(智能体上下文,预设号)
    安装初始模型选择(智能体上下文,模型选择)
