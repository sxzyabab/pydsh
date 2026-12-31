'present 工具产出的耐久文件交付'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
__all__=['呈现文件','呈现文件字段']

#已呈现文件的线协议字段：path 必填，description 可选。
呈现文件字段=('path','description')

@数据类(frozen=True)
class 呈现文件:
    '一条已声明的交付文件。路径保持调用方给出的原文'
    路径:str
    说明:str|None=None

    @classmethod
    def 从原始(类,数据:dict)->呈现文件:
        '从工具参数或结果字典读出一条文件'
        说明=None
        if 'description' in 数据 and 数据['description'] is not None:
            说明=数据['description']
        return 类(数据['path'],说明)

    def 转字典(自身)->dict:
        '写成线协议字典。没有说明时省略该键'
        结果={'path':自身.路径}
        if 自身.说明 is not None:
            结果['description']=自身.说明
        return 结果
