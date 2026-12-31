'面向模型的引用信封所用的标签安全 JSON 序列化。标签安全是把小于号写成 Unicode 转义，避免源数据拼出开标签'
from __future__ import annotations
lazy import json

class 会话引用序列化工具:
    '围绕引用信封所用标签安全 JSON 序列化的操作'

    @staticmethod
    def 序列化标签安全JSON(待序列值:object)->str:
        '序列化 JSON，同时阻止源数据拼出类似 XML 的开标签。解析结果不变，且数据中不含字面量 `<'
        try:
            序列文本=json.dumps(待序列值,ensure_ascii=False,separators=(',',':'))
        except (TypeError,ValueError) as 错误:
            raise TypeError('session-reference 数据无法序列化为 JSON') from 错误
        if not isinstance(序列文本,str):
            raise TypeError('session-reference 数据无法序列化为 JSON')
        return 序列文本.replace('<','\\u003c')
