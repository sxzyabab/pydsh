'从公开窄入口组装的 pi-ai 模型辅助'
from __future__ import annotations
lazy import pi_ai#外部依赖胶水（pi-ai SDK）
lazy from .目录 import 思考档位列表#思考档升级序

__all__=('模型工具',)#仅中文公开名

class 模型工具:
    'pi-ai 集合、静态提供方与模型元数据的窄入口封装'
    @staticmethod
    def 创建模型集(选项:object=None)->object:
        '创建空的 pi-ai 集合，不导入其聚合入口'
        if 选项 is None:
            模型集=pi_ai.builtinModels()
        else:
            模型集=pi_ai.builtinModels(选项)
        模型集.clearProviders()
        return 模型集

    @staticmethod
    def 创建提供方(输入:dict)->dict:
        '创建配置自定义路由所用的静态、单协议提供方'
        def 取模型()->object:
            return 输入['models']

        def 协议流(模型:object,上下文:object,选项:object)->object:
            return 输入['api'].stream(模型,上下文,选项)

        def 简化流(模型:object,上下文:object,选项:object)->object:
            return 输入['api'].stream_simple(模型,上下文,选项)
        结果={'id':输入['id'],'name':输入['name'],'auth':输入['auth'],
              'getModels':取模型,'stream':协议流,'streamSimple':简化流}
        if 'baseUrl' in 输入:
            结果['baseUrl']=输入['baseUrl']
        return 结果

    @staticmethod
    def 取受支持思考档(模型:object)->list:
        '从 pi-ai 公开模型元数据解析可选推理档'
        if not getattr(模型,'reasoning',False):
            return ['off']
        结果=[]
        映射=getattr(模型,'thinkingLevelMap',None) or {}
        for 力度档 in 思考档位列表:
            if 力度档 in 映射 and 映射[力度档] is None:
                continue
            #xhigh 和 max 没有显式映射就不提供
            if 力度档=='xhigh' or 力度档=='max':
                if 力度档 not in 映射:
                    continue
            结果.append(力度档)
        return 结果

    @staticmethod
    def 兼容值(兼容:object,字段名:str)->object:
        '配置合并后的 compat 是 dict，活模型上的 compat 是对象'
        if isinstance(兼容,dict):
            if 字段名 not in 兼容:
                return None
            return 兼容[字段名]
        return getattr(兼容,字段名,None)

    @classmethod
    def 对话更新(类,模型:object)->dict:
        '按模型协议能力给出系统提示与工具历史的更新方式'
        兼容=getattr(模型,'compat',None)
        if 兼容 is None or not 类.兼容值(兼容,'supportsMidConvoSystemMessages'):
            return {}
        更新={'systemPromptUpdate':'in-history'}
        协议=getattr(模型,'api',None)
        if 协议=='anthropic-messages' and 类.兼容值(兼容,'supportsMidConvoToolChanges'):
            更新['toolUpdate']='in-history'
        elif 协议=='openai-completions' and 类.兼容值(兼容,'supportsMidConvoToolAdditions'):
            更新['toolUpdate']='addition-only'
        elif 协议 in ('openai-responses','azure-openai-responses','openai-codex-responses') and (
                类.兼容值(兼容,'supportsAdditionalTools') or 类.兼容值(兼容,'supportsToolSearch')):
            更新['toolUpdate']='addition-only'
        return 更新
