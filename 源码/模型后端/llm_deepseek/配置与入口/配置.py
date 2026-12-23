'DeepSeek 插件配置与完整请求局部解析'
from __future__ import annotations
from math import isfinite as 是否有限
from typing import TYPE_CHECKING as 仅类型检查
from urllib.parse import urlparse as 解析网址
from dataclasses import dataclass as 数据类
from ....依赖.schemastery import 字符串字段,整数字段,列表字段,枚举字段,常量字段,数字字段,复合类型字段
from ....凭据.凭据 import 凭证引用
from ....工具.超时 import 定时器延迟上限毫秒
from ....基础设施.通用工具 import 是否整值数
from ...llm import 重试政策工具
from .默认值 import (
    默认流空闲超时毫秒,默认上下文窗口,默认最大令牌,默认最大内联请求图字节,
    默认图片卸载字节量子,默认内联图片卸载字节量子,默认图片卸载张数量子,
    默认文件过期秒,默认文件刷新边距秒,默认文件配额清理批,默认文件接口超时毫秒,
)
from ..模型与定价.模型目录 import 默认模型列表
from ..模型与定价.请求定价 import 默认最大请求文件字节,默认每请求最大图片数,默认请求图最大字节
from ..异常 import 深求配置错误#配置校验失败
if 仅类型检查:
    from ....工具.启动环境 import 启动环境快照

__all__=(
    '配置','公开基址','消息基址','解析适配器选项','深求配置错误','默认接口密钥环境','朴素选项',
    '文件政策',
)

@数据类(frozen=True)
class 文件政策:
    'Files 上传的过期秒、刷新边距与一次配额清理张数'
    过期秒:int
    刷新边距秒:int
    配额清理批:int

默认接口密钥环境='DEEPSEEK_API_KEY'
最小正数=5e-324
模型模态=('text','image')
公开基址='https://api.deepseek.com/anthropic'
消息基址=公开基址
基址环境='DEEPSEEK_BASE_URL'

目录模型={
    'id':字符串字段(可空=False),
    'name':字符串字段(),
    'description':字符串字段(),
    'contextWindow':整数字段(最小=1),
    'maxTokens':整数字段(最小=1),
    'inputModalities':列表字段(枚举字段(常量字段('text'),常量字段('image')),默认值=['text']),
    'imagePixelBudget':复合类型字段(整数字段(最小=1),常量字段('low')),
    'imageMaxBytes':整数字段(最小=1),
    'systemPromptUpdate':常量字段('in-history'),
    'toolUpdate':复合类型字段(常量字段('in-history'),常量字段('addition-only')),
}
配置={
    'apiKeyEnv':字符串字段(默认值=默认接口密钥环境),
    'baseURL':字符串字段(),
    'thinking':枚举字段(常量字段('enabled'),常量字段('disabled')),
    'reasoningEffort':枚举字段(常量字段('off'),常量字段('low'),常量字段('high'),常量字段('max')),
    'maxTokens':整数字段(最小=1,默认值=默认最大令牌),
    'defaultContextWindow':整数字段(最小=1,默认值=默认上下文窗口),
    'models':列表字段(目录模型),
    'streamIdleTimeoutMs':数字字段(最小=最小正数,最大=定时器延迟上限毫秒,默认值=默认流空闲超时毫秒),
    'maxRequestFilesBytes':整数字段(最小=1,默认值=默认最大请求文件字节),
    'maxInlineRequestImageBytes':整数字段(最小=1,默认值=默认最大内联请求图字节),
    'maxImagesPerRequest':整数字段(最小=1,默认值=默认每请求最大图片数),
    'imageOffloadByteQuantum':整数字段(最小=1,默认值=默认图片卸载字节量子),
    'inlineImageOffloadByteQuantum':整数字段(最小=1,默认值=默认内联图片卸载字节量子),
    'imageOffloadCountQuantum':整数字段(最小=1,默认值=默认图片卸载张数量子),
    'filesApiTimeoutMs':数字字段(最小=最小正数,最大=定时器延迟上限毫秒,默认值=默认文件接口超时毫秒),
    'fileExpiresAfterSeconds':整数字段(最小=3600,最大=2592000,默认值=默认文件过期秒),
    'fileRefreshMarginSeconds':整数字段(最小=0,默认值=默认文件刷新边距秒),
    'fileQuotaCleanupBatch':整数字段(最小=1,最大=1000,默认值=默认文件配额清理批),
    'retryPolicy':'重试政策模式',
}

class 目录条目校验器:
    '建议模型目录的逐条校验与规范化'
    @staticmethod
    def 校验(模型:dict)->dict:
        '校验一条目录模型，返回只含已知字段的规范化条目'
        #imageDetail 已退役，id 和名称不能为空
        if 'imageDetail' in 模型:
            raise 深求配置错误('llm-deepseek: 目录模型不再支持 imageDetail，请改用 imagePixelBudget')
        if len(模型['id'])==0:
            raise 深求配置错误('llm-deepseek: 目录模型 id 不得为空')
        if 'name' in 模型 and 模型['name'] is not None and len(模型['name'])==0:
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 的名称为空')
        #窗口、令牌上限和输入模态都要合法，且模态不能空、不能重复
        if 'contextWindow' in 模型 and (not 是否整值数(模型['contextWindow']) or 模型['contextWindow']<=0):
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 的 contextWindow 必须是正整数')
        if 'maxTokens' in 模型 and (not 是否整值数(模型['maxTokens']) or 模型['maxTokens']<=0):
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 的 maxTokens 必须是正整数')
        模态=模型['inputModalities'] if 'inputModalities' in 模型 and 模型['inputModalities'] is not None else ['text']
        if len(模态)==0:
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 的 inputModalities 不得为空')
        for 模态项 in 模态:
            if 模态项 not in 模型模态:
                raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 的 inputModalities 只能包含 "text" 与 "image"')
        if len(set(模态))!=len(模态):
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 的 inputModalities 不得包含重复项')
        #只有带 image 的模型才能声明图片预算和字节上限
        有图='image' in 模态
        if not 有图 and (('imagePixelBudget' in 模型 and 模型['imagePixelBudget'] is not None)
                or ('imageMaxBytes' in 模型 and 模型['imageMaxBytes'] is not None)):
            raise 深求配置错误('llm-deepseek: 仅文本的目录模型 "'+模型['id']+'" 不能声明图片请求上限')
        if ('imagePixelBudget' in 模型 and 模型['imagePixelBudget'] is not None
                and 模型['imagePixelBudget']!='low'
                and (not 是否整值数(模型['imagePixelBudget']) or 模型['imagePixelBudget']<=0)):
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 的 imagePixelBudget 必须是 "low" 或正整数')
        if ('imageMaxBytes' in 模型 and 模型['imageMaxBytes'] is not None
                and (not 是否整值数(模型['imageMaxBytes']) or 模型['imageMaxBytes']<=0)):
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 的 imageMaxBytes 必须是正整数')
        #系统提示和工具更新只接受文档里列出的那几个值
        更新模式=模型['systemPromptUpdate'] if 'systemPromptUpdate' in 模型 else None
        if 更新模式 is not None and 更新模式!='in-history':
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 若给出 systemPromptUpdate，则必须是 "in-history"')
        工具更新=模型['toolUpdate'] if 'toolUpdate' in 模型 else None
        if 工具更新 is not None and 工具更新 not in ('in-history','addition-only'):
            raise 深求配置错误('llm-deepseek: 目录模型 "'+模型['id']+'" 若给出 toolUpdate，则必须是 "in-history" 或 "addition-only"')
        #通过后才收进目录条目，省略的字段不补 null
        条目={'id':模型['id'],'inputModalities':list(模态)}
        if 'name' in 模型:
            条目['name']=模型['name']
        if 'description' in 模型:
            条目['description']=模型['description']
        if 'contextWindow' in 模型:
            条目['contextWindow']=模型['contextWindow']
        if 'maxTokens' in 模型:
            条目['maxTokens']=模型['maxTokens']
        if 更新模式 is not None:
            条目['systemPromptUpdate']=更新模式
        if 工具更新 is not None:
            条目['toolUpdate']=工具更新
        if 有图:
            if 'imagePixelBudget' in 模型 and 模型['imagePixelBudget'] is not None:
                条目['imagePixelBudget']=模型['imagePixelBudget']
            条目['imageMaxBytes']=模型['imageMaxBytes'] if 'imageMaxBytes' in 模型 and 模型['imageMaxBytes'] is not None else 默认请求图最大字节
        return 条目

    @classmethod
    def 解析目录(类,模型列表:list|None)->list:
        '解析、校验并拆离建议模型目录'
        见过的标识=set()
        结果=[]
        for 模型 in (模型列表 if 模型列表 is not None else 默认模型列表):
            #id 不能重复，通过后才收进目录条目
            if 模型['id'] in 见过的标识:
                raise 深求配置错误('llm-deepseek: 目录模型重复 "'+模型['id']+'"')
            条目=类.校验(模型)
            见过的标识.add(条目['id'])
            结果.append(条目)
        return 结果

class 适配器选项校验器:
    '原始配置到已校验连接事实的逐项校验'
    @staticmethod
    def 正整数(原始配置:dict,键:str,默认值:int)->int|float:
        '取正整数配置项'
        值=原始配置[键] if 键 in 原始配置 else 默认值
        if not 是否整值数(值) or 值<=0:
            raise 深求配置错误('llm-deepseek: '+键+' 必须是正整数')
        return 值

    @staticmethod
    def 正有限数(原始配置:dict,键:str,默认值:int|float)->int|float:
        '取不超过定时器上限的正有限数配置项'
        值=原始配置[键] if 键 in 原始配置 else 默认值
        if not 是否有限(值) or 值<=0 or 值>定时器延迟上限毫秒:
            raise 深求配置错误('llm-deepseek: '+键+' 必须是不超过 '+str(定时器延迟上限毫秒)+' 的正有限数')
        return 值

    @staticmethod
    def 基址(原始配置:dict,环境:启动环境快照|None)->str:
        '基址优先用配置，否则读 DEEPSEEK_BASE_URL，且不能带凭证、查询或片段'
        if 'baseURL' in 原始配置 and 原始配置['baseURL'] is not None:
            基址=原始配置['baseURL']
        else:
            环境项=环境[基址环境] if 环境 is not None else None
            if 环境项 is not None:
                基址=环境项['value']
            else:
                基址=公开基址
        解析=解析网址(基址)
        if 解析.scheme not in ('http','https') or 解析.username or 解析.password or 解析.query or 解析.fragment:
            raise 深求配置错误('llm-deepseek: Messages 的 baseURL 必须是不带凭证、查询或片段的 HTTP(S) 根')
        return 基址

    @classmethod
    def 解析(类,原始配置:dict,环境:启动环境快照|None=None)->dict:
        '从原始配置到已校验连接事实的那一次显式解析步骤'
        #protocol 不能配置；思考关闭时力度只能是 off
        if 'protocol' in 原始配置:
            raise 深求配置错误('llm-deepseek: protocol 不可配置；请去掉它，并使用兼容 Messages 的 baseURL')
        思考=原始配置['thinking'] if 'thinking' in 原始配置 else None
        力度=原始配置['reasoningEffort'] if 'reasoningEffort' in 原始配置 else None
        if 思考=='disabled' and 力度 is not None and 力度!='off':
            raise 深求配置错误('llm-deepseek: thinking 关闭时，reasoningEffort 只能配置为 "off"')
        上限=类.正整数(原始配置,'maxTokens',默认最大令牌)
        窗口=类.正整数(原始配置,'defaultContextWindow',默认上下文窗口)
        空闲超时=类.正有限数(原始配置,'streamIdleTimeoutMs',默认流空闲超时毫秒)
        #文件字节、内联图和卸载量子都要是正整数，且量子不超过对应上限
        请求文件字节=类.正整数(原始配置,'maxRequestFilesBytes',默认最大请求文件字节)
        内联图字节=类.正整数(原始配置,'maxInlineRequestImageBytes',默认最大内联请求图字节)
        每请求张数=类.正整数(原始配置,'maxImagesPerRequest',默认每请求最大图片数)
        卸载字节量子=类.正整数(原始配置,'imageOffloadByteQuantum',默认图片卸载字节量子)
        if 卸载字节量子>请求文件字节:
            raise 深求配置错误('llm-deepseek: imageOffloadByteQuantum 不得超过 maxRequestFilesBytes')
        内联卸载字节量子=类.正整数(原始配置,'inlineImageOffloadByteQuantum',默认内联图片卸载字节量子)
        if 内联卸载字节量子>内联图字节:
            raise 深求配置错误('llm-deepseek: inlineImageOffloadByteQuantum 不得超过 maxInlineRequestImageBytes')
        卸载张数量子=类.正整数(原始配置,'imageOffloadCountQuantum',默认图片卸载张数量子)
        if 卸载张数量子>每请求张数:
            raise 深求配置错误('llm-deepseek: imageOffloadCountQuantum 不得超过 maxImagesPerRequest')
        #文件接口超时、过期、刷新边距和清理批要落在接口允许的区间
        文件超时=类.正有限数(原始配置,'filesApiTimeoutMs',默认文件接口超时毫秒)
        过期秒=原始配置['fileExpiresAfterSeconds'] if 'fileExpiresAfterSeconds' in 原始配置 else 默认文件过期秒
        if not 是否整值数(过期秒) or 过期秒<3600 or 过期秒>2592000:
            raise 深求配置错误('llm-deepseek: fileExpiresAfterSeconds 必须是 3600 到 2592000 的整数')
        刷新边距=原始配置['fileRefreshMarginSeconds'] if 'fileRefreshMarginSeconds' in 原始配置 else 默认文件刷新边距秒
        if isinstance(刷新边距,bool) or not isinstance(刷新边距,(int,float)) or 刷新边距!=int(刷新边距) or 刷新边距<0 or 刷新边距>=过期秒:
            raise 深求配置错误('llm-deepseek: fileRefreshMarginSeconds 必须是小于 fileExpiresAfterSeconds 的非负整数')
        清理批=原始配置['fileQuotaCleanupBatch'] if 'fileQuotaCleanupBatch' in 原始配置 else 默认文件配额清理批
        if not 是否整值数(清理批) or 清理批<=0 or 清理批>1000:
            raise 深求配置错误('llm-deepseek: fileQuotaCleanupBatch 必须是 1 到 1000 的整数')
        return {
            'apiKeyEnv':凭证引用(原始配置['apiKeyEnv'] if 'apiKeyEnv' in 原始配置 else 默认接口密钥环境),
            'baseURL':适配器选项校验器.基址(原始配置,环境),
            'defaults':{
                'thinking':思考,
                'reasoningEffort':力度,
            },
            'maxTokens':上限,
            'defaultContextWindow':窗口,
            'models':目录条目校验器.解析目录(原始配置['models'] if 'models' in 原始配置 else None),
            'streamIdleTimeoutMs':空闲超时,
            'maxRequestFilesBytes':请求文件字节,
            'maxInlineRequestImageBytes':内联图字节,
            'maxImagesPerRequest':每请求张数,
            'imageOffloadByteQuantum':卸载字节量子,
            'inlineImageOffloadByteQuantum':内联卸载字节量子,
            'imageOffloadCountQuantum':卸载张数量子,
            'filesApiTimeoutMs':文件超时,
            'filePolicy':文件政策(过期秒,刷新边距,清理批),
            'retryPolicy':重试政策工具.解析重试政策(
                原始配置['retryPolicy'] if 'retryPolicy' in 原始配置 else None,'llm-deepseek: retryPolicy'),
        }

def 朴素选项(配置值:dict)->dict:
    '读出已校验配置后面的当前值'
    结果={}
    for 字段名,字段值 in 配置值.items():
        if hasattr(字段值,'get') and callable(字段值.get):
            结果[字段名]=字段值.get()
        else:
            结果[字段名]=字段值
    return 结果

def 解析适配器选项(原始配置:dict,环境:启动环境快照|None=None)->dict:
    '从原始配置到已校验连接事实的那一次显式解析步骤'
    return 适配器选项校验器.解析(原始配置,环境)
