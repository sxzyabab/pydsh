'最小原生思考元数据；耐久 Harness 块拥有全部响应文本'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...llm import 语言模型错误,回放状态非法

__all__=['回放工具']

class 回放工具:
    '提供方 JSON 对象的校验，以及 DeepSeek 原生回放信封的构造与读取'
    @staticmethod
    def 对象(原始值:object,回放:bool=False)->dict:
        '在提供方与耐久读取处拒绝畸形 JSON 对象。回放信封对不上时用回放状态非法'
        if not isinstance(原始值,dict):
            if 回放:
                raise 回放状态非法('DeepSeek 消息期望一个 JSON 对象')
            raise 语言模型错误('DeepSeek 消息期望一个 JSON 对象','MALFORMED_RESPONSE')
        return 原始值

    @staticmethod
    def 构造(模型:str,块列表:list)->dict:
        '构造响应元数据，不复制助手文本'
        return {'response':{'kind':'deepseek-messages','version':1,'model':模型},'blocks':块列表}

    @staticmethod
    def 不合法(细节:str):
        '不可用回放'
        raise 回放状态非法('DeepSeek 消息回放：'+细节)

    @classmethod
    def 读取(类,消息:dict,模型:str,降级:可调用|None=None)->list|None:
        '校验原生回放，序列化耐久内容前丢掉不可用元数据'
        try:
            return 类.校验(消息,模型)
        except 回放状态非法 as 错误:
            if 降级 is not None:
                降级(str(错误))
            return None

    @classmethod
    def 校验(类,消息:dict,模型:str)->list|None:
        '校验耐久回放信封'
        来源=消息['source']
        来源种类=来源['kind'] if 'kind' in 来源 else None
        #不是模型来源，或没有回放信封，就当这段没有回放
        if 来源种类!='model' or 'replayState' not in 来源 or 来源['replayState'] is None:
            return None
        #种类、版本、模型和块数都要和耐久消息对齐
        信封=类.对象(来源['replayState'],回放=True)
        响应=类.对象(信封['response'] if 'response' in 信封 else None,回放=True)
        响应种类=响应['kind'] if 'kind' in 响应 else None
        响应版本=响应['version'] if 'version' in 响应 else None
        if 响应种类!='deepseek-messages' or 响应版本!=1:
            类.不合法('不支持的种类或版本')
        响应模型=响应['model'] if 'model' in 响应 else None
        if 响应模型!=(来源['model'] if 'model' in 来源 else None):
            类.不合法('模型与助手来源模型不一致')
        块列表=信封['blocks'] if 'blocks' in 信封 else None
        if (not isinstance(块列表,list)) or len(块列表)!=len(消息['content']):
            类.不合法('块数量不一致')
        #逐块核对类型；签名只允许出现在 reasoning 上
        结果=[]
        下标=0
        for 原始块 in 块列表:
            回放块=类.对象(原始块,回放=True)
            内容块=消息['content'][下标] if 下标<len(消息['content']) else None
            类型=回放块['type'] if 'type' in 回放块 else None
            if 内容块 is None or 类型!=(内容块['type'] if 'type' in 内容块 else None) or 类型 not in ('text','reasoning','tool-call'):
                类.不合法('块类型不一致')
            签名=回放块['signature'] if 'signature' in 回放块 else None
            if 签名 is not None and (类型!='reasoning' or not isinstance(签名,str)):
                类.不合法('签名非法')
            条目={'type':类型}
            if isinstance(签名,str):
                条目['signature']=签名
            结果.append(条目)
            下标+=1
        #回放里的模型与这次请求不同，则整段不用
        if 响应模型!=模型:
            return None
        return 结果
