'会话检索分页用的不透明游标身份'
from __future__ import annotations

__all__=['检索游标']


class 检索游标:
    '检索游标的身份标记。游标内容由提供方编码，这里不解析也不校验'

    @staticmethod
    def 标记(游标值:object)->object:
        '为公开检索约定给已编码的提供方游标打品牌；原样返回'
        return 游标值
