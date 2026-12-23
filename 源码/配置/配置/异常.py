'''设置失败。

`设置错误` 是读不到、写不进、命名不合法的那一类，调用方当成这次设置没做成。
`设置冲突错误` 是读过之后修订变了，调用方要按冲突重读再写，不能当成普通拒绝。

没有 code。SETTINGS_CONFLICT 由设置控制器从类型映射成 settings/conflict。'''
from __future__ import annotations
__all__=['设置错误','设置冲突错误']

class 设置错误(Exception):
    '设置服务失败'

class 设置冲突错误(Exception):
    '因命名空间在调用方读过之后发生了移动而被拒绝的写入'
    def __init__(自身,命名空间:str,期望:int,实际:int):
        '期望与实际是修订号，冲突回执要原样带上'
        super().__init__(f'设置命名空间 "{命名空间}" 在读取之后变了（期望修订 {期望}，现在是 {实际}）')
        自身.expected=期望
        自身.actual=实际
