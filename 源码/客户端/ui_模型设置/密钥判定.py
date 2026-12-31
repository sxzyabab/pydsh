'密钥草稿的格式判定。字符集判定用模型后端的密钥契约，这里只补界面要的那几句说明'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass
lazy from ...模型后端.llm import 密钥工具

__all__=['密钥问题','密钥缺失','密钥空白','密钥非法','密钥判定工具']

环境行模式=re.compile(r'^[A-Z][A-Z0-9_]*=[^=]')


class 密钥问题:
    '密钥草稿不合格的那一类问题。每种问题带自己那一句说明'


@dataclass(frozen=True)
class 密钥缺失(密钥问题):
    '必填但一个字符都没填'

    def 说明(自身)->str:
        '必填时留空的那一句'
        return '请输入 API 密钥后继续。'


@dataclass(frozen=True)
class 密钥空白(密钥问题):
    '填了，但只有空白'

    def 说明(自身)->str:
        '只含空白的那一句'
        return '请输入 API 密钥；留空则保持已存储的密钥。'


@dataclass(frozen=True)
class 密钥非法(密钥问题):
    '含环境赋值行、引号包裹或非可打印字符'

    def 说明(自身)->str:
        '格式不合格的那一句'
        return '该 API 密钥格式错误，请检查。'


class 密钥判定工具:
    '密钥草稿的判定。空字段表示沿用已存密钥，不算问题'

    @staticmethod
    def 判定(草稿:str)->密钥问题|None:
        '判一次草稿，合格时是 None。字符集交给模型后端的密钥契约'
        if len(草稿)==0:
            return None
        值=草稿.strip()
        #环境赋值行与引号包裹是粘贴出错，不是密钥本身，先说这一句
        if 环境行模式.match(值) is not None or 密钥判定工具.被引号包裹(值):
            return 密钥非法()
        契约=密钥工具.规范化密钥(值)
        if 契约.通过 is True:
            return None
        if 契约.原因=='empty':
            return 密钥空白()
        return 密钥非法()

    @staticmethod
    def 被引号包裹(值:str)->bool:
        '整段被同一对引号包住'
        if len(值)<2:
            return False
        首=值[0]
        if 首!='"' and 首!="'" and 首!='`':
            return False
        return 值.endswith(首)
