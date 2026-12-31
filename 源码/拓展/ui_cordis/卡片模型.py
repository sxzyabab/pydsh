from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类

__all__=['定义卡','运行卡','动作卡','卡片工具']

@数据类(frozen=True)
class 定义卡:
    '一次定义调用摊开后的卡片。调用块上的线上字段不在这里'
    插件标识:object
    包标识:object
    名称:object
    用途:object
    宿主代码:object
    客户端代码:object
    输出:object
    错误摘要:object
    状态:str

@数据类(frozen=True)
class 运行卡:
    '一次运行调用摊开后的卡片。调用块上的线上字段不在这里'
    插件标识:object
    包标识:object
    运行标识:object
    模式:object
    序号:object
    输出:object
    错误摘要:object
    状态:str

@数据类(frozen=True)
class 动作卡:
    '一次停止或移除调用摊开后的卡片'
    插件标识:object
    输出:object
    错误摘要:object
    状态:str

class 卡片工具:
    '从工具调用块读参数、状态、结果文本与元对象'

    @staticmethod
    def 首行(文本:str)->str:
        '折叠成一行，给错误摘要用'
        位置=文本.find('\n')
        if 位置==-1:
            return 文本
        return 文本[:位置]

    @staticmethod
    def 串字段(源:dict,键:str)->str|None:
        '读非空字符串。空串和别的类型都当没有'
        值=源.get(键)
        if isinstance(值,str) and 值!='':
            return 值
        return None

    @staticmethod
    def 解析参数(原文:str)->dict|None:
        '解析调用参数。截断的 JSON 当没有'
        try:
            解析=json.loads(原文)
        except ValueError:
            return None
        if isinstance(解析,dict):
            return 解析
        return None

    @staticmethod
    def 结果文本(结果块:dict)->str|None:
        '把结果内容压成一段。没有正文时用错误名和码'
        段=[]
        for 内容项 in 结果块['content']:
            if isinstance(内容项,dict) and 内容项.get('type')=='text':
                段.append(内容项['text'])
            else:
                段.append(json.dumps(内容项,ensure_ascii=False,indent=2))
        文本='\n'.join(段)
        if 文本!='':
            return 文本
        错误=结果块.get('error')
        if 错误 is None:
            return None
        return str(错误['name'])+': '+str(错误['code'])

    @staticmethod
    def 调用状态(调用块:dict)->str:
        'running、ok、error 或 stopped'
        if 'kind' not in 调用块:
            return 'running'
        错误=调用块.get('error')
        if isinstance(错误,dict) and 错误.get('code')=='interrupted':
            return 'stopped'
        if 调用块.get('isError'):
            return 'error'
        return 'ok'

    @staticmethod
    def 元对象(调用块:dict)->dict|None:
        '成功落定且 meta 是对象时返回它'
        if 'kind' not in 调用块 or 调用块.get('isError'):
            return None
        元=调用块.get('meta')
        if isinstance(元,dict):
            return 元
        return None

    @staticmethod
    def 参数原文(调用块:dict,已落定:bool)->str:
        '落定从 call 取，进行中从块上取。缺了是空串'
        if 已落定:
            调用=调用块.get('call')
            原文=调用.get('argsRaw') if isinstance(调用,dict) else None
        else:
            原文=调用块.get('argsRaw')
        if isinstance(原文,str):
            return 原文
        return ''

