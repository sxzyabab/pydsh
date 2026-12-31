'对话调用配置'
from __future__ import annotations
lazy from copy import deepcopy

请求来源键='请求来源'
循环请求来源='智能体循环'

__all__=(
    '调用配置工具',
)

class 调用配置工具:
    '调用配置比较、循环请求标记与值拆离的静态操作'
    @staticmethod
    def 调用配置相等(左配置:dict,右配置:dict)->bool:
        '调用配置逐字段相等，含 stop 列表逐元素'
        if 左配置.get('provider')!=右配置.get('provider'):
            return False
        if 左配置.get('model')!=右配置.get('model'):
            return False
        if 左配置.get('reasoningEffort')!=右配置.get('reasoningEffort'):
            return False
        if 左配置.get('temperature')!=右配置.get('temperature'):
            return False
        if 左配置.get('maxTokens')!=右配置.get('maxTokens'):
            return False
        左停=左配置.get('stop')
        右停=右配置.get('stop')
        if 左停 is None or 右停 is None:
            return 左停 is 右停
        if len(左停)!=len(右停):
            return False
        for 下标 in range(len(左停)):
            if 左停[下标]!=右停[下标]:
                return False
        return True

    @staticmethod
    def 标记循环请求(请求:dict)->dict:
        '把请求标成智能体循环组装，调用方在适配器分派前会去掉这个字段'
        请求[请求来源键]=循环请求来源
        return 请求

    @staticmethod
    def 是否循环请求(请求:object)->bool:
        '测试请求是否由智能体循环组装'
        return isinstance(请求,dict) and 请求.get(请求来源键)==循环请求来源

    @staticmethod
    def 结构化克隆(值:object,引用表:dict|None=None)->object:
        '拆离一份值。环由 deepcopy 的备忘录复用'
        if 引用表 is None:
            return deepcopy(值)
        return deepcopy(值,引用表)
