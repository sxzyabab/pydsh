'被点中的目标按 JSON 比较，不看对象键的插入顺序'
from __future__ import annotations
lazy import json

__all__=['目标工具']

编码json=json.dumps


class 目标工具:
    '把菜单目标收成可比较的稳定文本'

    @staticmethod
    def 菜单目标键(目标:object)->str:
        '把捕获到的目标收成稳定文本。嵌套对象的键按字母序'
        def 整理(值:object)->object:
            '对象键排序，数组保持顺序，其余原样'
            if type(值) is dict:
                有序={}
                for 键 in sorted(值):
                    有序[键]=整理(值[键])
                return 有序
            if type(值) is list or type(值) is tuple:
                列=[]
                for 项 in 值:
                    列.append(整理(项))
                return 列
            return 值
        return 编码json(整理(目标),ensure_ascii=False,separators=(',',':'))
