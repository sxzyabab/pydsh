'''语音识别的提供方、准备状态、快照与转写结果。线路键只出现在从原始与转字典。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.标识构造 import 标识构造工具

__all__=[
    '语音提供方标识工具',
    '安装估算','准备步骤','下载失败','准备状态','提供方信息','提供方视图',
    '语音选择','语音快照','语音输入','转写结果','准备选项','语音提供方','语音准备',
]


class 语音提供方标识工具:
    '配置层识别器身份'
    @staticmethod
    def 语音提供方标识(原始:object)->object:
        '把原始值收成识别器身份'
        return 标识构造工具.标识构造(原始)


@数据类(frozen=True)
class 安装估算:
    '提供方给出的准备资源估计'
    建议磁盘字节:int
    预期内存字节:int
    最少分钟:int
    最多分钟:int

    @classmethod
    def 从原始(类,数据:dict|None)->安装估算|None:
        '从线路字典读出估算'
        if 数据 is None:
            return None
        return 类(数据['recommendedDiskBytes'],数据['expectedMemoryBytes'],数据['minimumMinutes'],数据['maximumMinutes'])

    def 转字典(自身)->dict:
        '写成线路字典'
        return {
            'recommendedDiskBytes':自身.建议磁盘字节,
            'expectedMemoryBytes':自身.预期内存字节,
            'minimumMinutes':自身.最少分钟,
            'maximumMinutes':自身.最多分钟,
        }


@数据类(frozen=True)
class 准备步骤:
    '准备过程中的一步'
    种类:str
    状态:str
    开始毫秒:int|None=None

    @classmethod
    def 从原始(类,数据:dict)->准备步骤:
        '从线路字典读出一步'
        开始=数据['startedAt'] if 'startedAt' in 数据 else None
        return 类(数据['kind'],数据['status'],开始)

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={'kind':自身.种类,'status':自身.状态}
        if 自身.开始毫秒 is not None:
            结果['startedAt']=自身.开始毫秒
        return 结果


@数据类(frozen=True)
class 下载失败:
    '下载失败的可展示原因'
    资源:str
    来源:str
    原因:str
    错误码:str|None=None
    状态码:int|None=None

    @classmethod
    def 从原始(类,数据:dict|None)->下载失败|None:
        '从线路字典读出下载失败'
        if 数据 is None:
            return None
        错误码=数据['code'] if 'code' in 数据 else None
        状态码=数据['status'] if 'status' in 数据 else None
        return 类(数据['resource'],数据['source'],数据['reason'],错误码,状态码)

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={'resource':自身.资源,'source':自身.来源,'reason':自身.原因}
        if 自身.错误码 is not None:
            结果['code']=自身.错误码
        if 自身.状态码 is not None:
            结果['status']=自身.状态码
        return 结果


@数据类(frozen=True)
class 准备状态:
    '提供方当前的准备阶段'
    阶段:str
    原因:str|None=None
    资源:str|None=None
    已完成字节:int|None=None
    总字节:int|None=None
    开始毫秒:int|None=None
    消息:str|None=None
    下载:下载失败|None=None
    步骤种类:str|None=None
    步骤:tuple=()

    @classmethod
    def 从原始(类,数据:dict)->准备状态:
        '从线路字典读出准备状态'
        步骤=()
        if 'steps' in 数据 and 数据['steps'] is not None:
            步骤=tuple(准备步骤.从原始(一项) for 一项 in 数据['steps'])
        下载=None
        if 'download' in 数据 and 数据['download'] is not None:
            下载=下载失败.从原始(数据['download'])
        return 类(
            数据['phase'],
            数据['reason'] if 'reason' in 数据 else None,
            数据['resource'] if 'resource' in 数据 else None,
            数据['completedBytes'] if 'completedBytes' in 数据 else None,
            数据['totalBytes'] if 'totalBytes' in 数据 else None,
            数据['startedAt'] if 'startedAt' in 数据 else None,
            数据['message'] if 'message' in 数据 else None,
            下载,
            数据['step'] if 'step' in 数据 else None,
            步骤,
        )

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={'phase':自身.阶段}
        if 自身.原因 is not None:
            结果['reason']=自身.原因
        if 自身.资源 is not None:
            结果['resource']=自身.资源
        if 自身.已完成字节 is not None:
            结果['completedBytes']=自身.已完成字节
        if 自身.总字节 is not None:
            结果['totalBytes']=自身.总字节
        if 自身.开始毫秒 is not None:
            结果['startedAt']=自身.开始毫秒
        if 自身.消息 is not None:
            结果['message']=自身.消息
        if 自身.下载 is not None:
            结果['download']=自身.下载.转字典()
        if 自身.步骤种类 is not None:
            结果['step']=自身.步骤种类
        if len(自身.步骤)>0:
            结果['steps']=[一项.转字典() for 一项 in 自身.步骤]
        return 结果


@数据类(frozen=True)
class 提供方信息:
    '识别器对外公开的事实'
    标识:str
    名称:str
    位置:str
    语言:tuple
    安装估算:安装估算|None=None
    下载源:tuple=()

    @classmethod
    def 从原始(类,数据:dict)->提供方信息:
        '从线路字典读出提供方信息'
        估算=None
        if 'setupEstimate' in 数据 and 数据['setupEstimate'] is not None:
            估算=安装估算.从原始(数据['setupEstimate'])
        下载源=()
        if 'downloadSources' in 数据 and 数据['downloadSources'] is not None:
            下载源=tuple(数据['downloadSources'])
        return 类(数据['id'],数据['name'],数据['location'],tuple(数据['languages']),估算,下载源)

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={
            'id':自身.标识,'name':自身.名称,'location':自身.位置,
            'languages':list(自身.语言),
        }
        if 自身.安装估算 is not None:
            结果['setupEstimate']=自身.安装估算.转字典()
        if len(自身.下载源)>0:
            结果['downloadSources']=list(自身.下载源)
        return 结果


@数据类(frozen=True)
class 提供方视图:
    '提供方信息加上当前准备状态'
    标识:str
    名称:str
    位置:str
    语言:tuple
    准备:准备状态
    安装估算:安装估算|None=None
    下载源:tuple=()

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={
            'id':自身.标识,'name':自身.名称,'location':自身.位置,
            'languages':list(自身.语言),'preparation':自身.准备.转字典(),
        }
        if 自身.安装估算 is not None:
            结果['setupEstimate']=自身.安装估算.转字典()
        if len(自身.下载源)>0:
            结果['downloadSources']=list(自身.下载源)
        return 结果


@数据类(frozen=True)
class 语音选择:
    '当前默认提供方与语言'
    提供方标识:str
    语言:str
    模式:str='explicit'

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'mode':自身.模式,'providerId':自身.提供方标识,'language':自身.语言}


@数据类(frozen=True)
class 语音快照:
    '提供方名单与当前选择'
    提供方:tuple
    选择:语音选择

    def 转字典(自身)->dict:
        '写成线路字典'
        return {
            'providers':[一项.转字典() for 一项 in 自身.提供方],
            'selection':自身.选择.转字典(),
        }


@数据类(frozen=True)
class 语音输入:
    '一次转写的录音与语言'
    音频:object
    语言:str


@数据类(frozen=True)
class 转写结果:
    '一次转写的文本与耗时'
    文本:str
    音频秒:float
    推断秒:float

    @classmethod
    def 从原始(类,数据:dict)->转写结果:
        '从线路字典读出转写结果'
        return 类(数据['text'],数据['audioSeconds'],数据['inferenceSeconds'])

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'text':自身.文本,'audioSeconds':自身.音频秒,'inferenceSeconds':自身.推断秒}


@数据类(frozen=True)
class 准备选项:
    '一次准备任务可选的下载源'
    下载源:str|None=None

    @classmethod
    def 从原始(类,数据:dict|None)->准备选项|None:
        '从线路字典读出准备选项'
        if 数据 is None:
            return None
        下载源=数据['downloadSource'] if 'downloadSource' in 数据 else None
        return 类(下载源)


class 语音准备:
    '提供方的准备控制'
    def __init__(自身,快照:可调用,订阅:可调用,准备:可调用,取消:可调用):
        '四条准备动作'
        自身.快照=快照
        自身.订阅=订阅
        自身.准备=准备
        自身.取消=取消


class 语音提供方:
    '一条已登记的识别器'
    def __init__(自身,信息:提供方信息,转写:可调用,准备:语音准备|None=None):
        '信息、转写入口与可选准备'
        自身.信息=信息
        自身.转写=转写
        自身.准备=准备
