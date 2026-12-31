'GitHub 远端与拉取请求网址的解析，以及写进请求前的校验'
from __future__ import annotations
lazy import json,re
lazy from ...基础设施.通用工具 import 是否整值数

__all__=['网址工具']

段名正则=re.compile(r'^[A-Za-z0-9_.-]+$')

class 网址工具:
    'GitHub 主人名、仓库名与变更请求引用校验'
    @staticmethod
    def 是段名(段文本:object)->bool:
        'GitHub 允许的主人或仓库名，且不是点路径'
        return isinstance(段文本,str) and 段名正则.fullmatch(段文本) is not None and 段文本!='.' and 段文本!='..'

    @staticmethod
    def 核对仓库(引用:dict)->dict:
        '主人、仓库名和正整数编号都能写进请求时返回仓库，否则抛出'
        仓库=引用['repository']
        主人=仓库['owner']
        名称=仓库['name']
        if not 网址工具.是段名(主人) or not 网址工具.是段名(名称):
            raise RuntimeError('forge-github: invalid repository '+json.dumps(主人+'/'+名称,ensure_ascii=False))
        编号=引用['number']
        if not 是否整值数(编号) or 编号<=0:
            raise RuntimeError('forge-github：拉取请求编号无效 '+str(编号))
        return 仓库
