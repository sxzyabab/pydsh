'临时审阅预览的地址形态。这种地址不进已记录历史'
from __future__ import annotations
lazy import re
lazy from .计划 import 计划地址

__all__=['审阅预览地址']

审阅地址正则=re.compile(r'^dsh-resource://plan-review/[^/?#]+/[^/?#]+$')#会话标识与审阅键两段


class 审阅预览地址:
    '临时审阅预览的资源地址。两段都由调用方编码好再拼进来'

    @staticmethod
    def 是否临时(地址:str)->bool:
        '是不是临时审阅预览地址'
        return 审阅地址正则.match(地址) is not None

    @staticmethod
    def 成文本(会话标识:str,审阅键:str)->str:
        '按会话与审阅键拼临时审阅地址'
        return ('dsh-resource://plan-review/'
            +计划地址.编码段(会话标识)+'/'+计划地址.编码段(审阅键))
