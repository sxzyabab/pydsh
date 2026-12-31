'enable_official_plugin 通过校验后的名字。name 是 details 的线上字段'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['插件名']


@数据类(frozen=True)
class 插件名:
    '去掉空白后的插件名'
    名称:str

    @classmethod
    def 从原始(类,数据:object)->插件名|None:
        '从 details 字典读出名字'
        if type(数据) is not dict or 'name' not in 数据 or not isinstance(数据['name'],str):
            return None
        文本=数据['name'].strip()
        if 文本=='':
            return None
        return 类(文本)

    def 转字典(自身)->dict:
        '写成 details 字典'
        return {'name':自身.名称}
