from __future__ import annotations

__all__=['导航工具']


class 导航工具:
    '读已保存导航里当前选中的地址'

    @staticmethod
    def 当前浏览器目标(状态:dict|None)->dict|None:
        '读已保存导航里当前选中的地址。没有记录或下标无效则没有'
        if 状态 is None or 状态['index']<0:
            return None
        return 状态['entries'][状态['index']]
