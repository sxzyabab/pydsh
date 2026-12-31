'最终 LLM 适配器边界所抛值的归一化与终止结果转换'
from __future__ import annotations
lazy from ....基础设施.通用工具 import 是否整值数,是否正有限数
lazy from ..异常 import harness错误

__all__=('适配器失败工具',)

失败兜底='语言模型适配器失败'

class 适配器失败工具:
    '适配器抛出值到可序列化失败事实与终止块的静态转换'
    @staticmethod
    def 归一化语言模型失败(值:object)->dict:
        '从适配器抛出的值上拆下可序列化的提供方事实'
        if isinstance(值,Exception):
            错误=值
        else:
            错误=harness错误(适配器失败工具.抛出消息(值),'UNKNOWN',{'cause':值})
        携带=适配器失败工具.自有失败快照(错误)
        if 携带 is not None and 携带['code']==适配器失败工具.自有错误码(错误):
            return 携带
        return {'message':适配器失败工具.错误消息(错误),'code':适配器失败工具.harness错误码(错误)}

    @staticmethod
    def 抛出消息(值:object)->str:
        '渲染非 Error 抛出，不让敌对强制转换逃出归一化'
        try:
            消息=str(值)
        except Exception:
            return 失败兜底
        if len(消息)>0:
            return 消息
        return 失败兜底

    @staticmethod
    def 自有错误码(错误:object)->object:
        '读取外来 Error 的自有数据型 code，不调用访问器'
        try:
            字典=错误.__dict__
        except Exception:
            return None
        if 'code' not in 字典:
            return None
        return 字典['code']

    @staticmethod
    def 自有失败快照(错误:object)->dict|None:
        '快照一个自有数据属性，不调用访问器'
        try:
            字典=错误.__dict__
        except Exception:
            return None
        if 'failure' not in 字典:
            return None
        return 适配器失败工具.失败快照(字典['failure'])

    @staticmethod
    def 失败快照(值:object)->dict|None:
        '校验并拆离任意可序列化失败载荷'
        if not isinstance(值,dict):
            return None
        #message 和 code 必须非空；可选字段类型不对，或读取抛错，就整份丢掉
        try:
            消息=值.get('message')
            码=值.get('code')
            if not isinstance(消息,str) or len(消息)==0:
                return None
            if not isinstance(码,str) or len(码)==0:
                return None
            事实={'message':消息,'code':码}
            if 'status' in 值:
                状态=值['status']
                if not 是否整值数(状态) or 状态<100 or 状态>599:
                    return None
                事实['status']=状态
            if 'providerRetryAfterMs' in 值:
                建议等待=值['providerRetryAfterMs']
                if not 是否正有限数(建议等待):
                    return None
                事实['providerRetryAfterMs']=建议等待
            if 'requestId' in 值:
                请求标识=值['requestId']
                if not isinstance(请求标识,str) or len(请求标识)==0:
                    return None
                事实['requestId']=请求标识
            if 'offloadImages' in 值:
                卸载=值['offloadImages']
                if not 是否整值数(卸载) or 卸载<=0:
                    return None
                事实['offloadImages']=卸载
            return 事实
        except Exception:
            return None

    @staticmethod
    def 错误消息(错误:object)->str:
        '读取错误消息，访问器抛错时保留可序列化的兜底说明'
        try:
            消息=错误.message
        except Exception:
            return 失败兜底
        if isinstance(消息,str) and len(消息)>0:
            return 消息
        return 失败兜底

    @staticmethod
    def harness错误码(错误:object)->str:
        '只信任 harness 自有 code；第三方 SDK 的 code 不是我们的分类'
        if isinstance(错误,harness错误):
            return 错误.code
        return 'UNKNOWN'

    @staticmethod
    def 适配器失败块(错误:object)->dict:
        '把一次适配器抛出转换成流协议的终止结果'
        失败=适配器失败工具.归一化语言模型失败(错误)
        if 'code' in 失败 and 失败['code']=='ABORTED':
            原因={'kind':'aborted','failure':失败}
        else:
            原因={'kind':'error','failure':失败}
        return {'type':'finish','reason':原因}
