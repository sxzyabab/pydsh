'''浏览失败。三种处置，线路码不在这里。

`目录不可读` 是这一层列不出来，调用方换路径或放弃。
`目录已存在` 是创建撞上已有目录，同时是 FileExistsError。
`目录创建失败` 是创建没做成，且不是因为已经存在。

directory-picker/* 由工作区控制器从这三个类型映射。'''
from __future__ import annotations
__all__=['目录选择器错误','目录不可读','目录已存在','目录创建失败']

class 目录选择器错误(OSError):
    '浏览失败。path 是绝对路径'
    def __init__(自身,绝对路径:object,说明:str):
        super().__init__(说明)
        自身.path=绝对路径

class 目录不可读(目录选择器错误):
    '这一层列不出来'

class 目录已存在(目录选择器错误,FileExistsError):
    '要创建的目录已经在'

class 目录创建失败(目录选择器错误):
    '创建没做成，且不是因为已经存在'
