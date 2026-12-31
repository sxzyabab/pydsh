'附件标识构造'
from __future__ import annotations
lazy from ...工具.标识构造 import 标识构造工具#名义类型原语
__all__=['附件标识工具']

class 附件标识工具:
    '把后端产出的不透明标识做成附件标识或图像变体标识'

    @staticmethod
    def 附件标识(值:object)->object:
        '把后端产出的不透明标识做成附件标识'
        return 标识构造工具.标识构造(值)

    @staticmethod
    def 图像变体标识(值:object)->object:
        '把附件提供方产出的不透明变换标识做成图像变体标识'
        return 标识构造工具.标识构造(值)
