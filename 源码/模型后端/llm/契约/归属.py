'发给 LLM 提供方的静态公开应用身份'
from __future__ import annotations

__all__=('版本','应用身份','归属工具')#仅中文公开名

版本='0.2.1-alpha.2'#来自本包清单，绝不手抄漂移

应用身份=frozendict({
    'product':'deepseek-harness',
    'version':版本,
    'url':'https://github.com/deepseek-ai/deepseek-harness',
})

class 归属工具:
    '应用身份到提供方请求头字段的纯转换'
    @staticmethod
    def 用户代理(身份:dict|None=None)->str:
        '标准 User-Agent 值：product/version (+url)'
        if 身份 is None:
            身份=应用身份
        return 身份['product']+'/'+身份['version']+' (+'+身份['url']+')'

    @staticmethod
    def 归属头(身份:dict|None=None)->dict:
        '构造适配器在每条提供方请求上必须发送的归属头'
        if 身份 is None:#省略不能压制归属
            身份=应用身份
        return {'user-agent':归属工具.用户代理(身份)}#目前只发 user-agent
