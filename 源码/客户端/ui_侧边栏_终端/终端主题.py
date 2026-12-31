from __future__ import annotations
lazy from .终端光标 import 颜色工具#sRGB 相对亮度

__all__=['终端主题']


class 终端主题:
    '页面计算样式给出的终端默认色。只认 DSH 主题，不跟踪程序发来的调色序列'
    def __init__(自身):
        '还没有计算色'
        自身.背景=''
        自身.前景=''

    def 更新(自身,背景:str|None,前景:str|None):
        '记下页面底色与字色'
        自身.背景=背景
        自身.前景=前景

    def 光标(自身)->dict:
        '按单元格对比挑光标填充与衬色。对比不足 3 时，浅底用黑、深底用白'
        前景=自身.前景
        背景=自身.背景
        if 前景 is None or 背景 is None or 前景=='' or 背景=='':
            return {'fill':'currentColor','accent':'transparent'}
        前景亮=颜色工具.亮度(前景)
        背景亮=颜色工具.亮度(背景)
        对比=(max(前景亮,背景亮)+0.05)/(min(前景亮,背景亮)+0.05)
        if 对比>=3:
            填充=前景
        elif 背景亮>0.179:#WCAG 里相对亮度 0.179 是浅色底的分界
            填充='#000000'
        else:
            填充='#ffffff'
        if 颜色工具.亮度(填充)>0.179:
            衬色='#000000'
        else:
            衬色='#ffffff'
        return {'fill':填充,'accent':衬色}
