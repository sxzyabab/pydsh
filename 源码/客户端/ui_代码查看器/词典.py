'''查看器覆盖的八种语言的文案。'''
from __future__ import annotations

__all__=['词典','语言表']

语言表=('zh','en','ja','es','fr','de','ru','pt')#覆盖的发布语言

文案={
    'zh':{
        'copy':'复制',
        'copied':'已复制',
        'copyFailed':'复制失败',
        'find':'在文件中查找',
        'findPlaceholder':'查找',
        'next':'下一处',
        'previous':'上一处',
        'close':'关闭',
        'matchCase':'区分大小写',
        'wholeWord':'整词匹配',
        'regex':'正则表达式',
        'noMatches':'没有匹配项',
        'partial':'查找只覆盖已加载的内容',
        'loadFailed':'代码查看器加载失败',
    },
    'en':{
        'copy':'Copy',
        'copied':'Copied',
        'copyFailed':'Copy failed',
        'find':'Find in file',
        'findPlaceholder':'Find',
        'next':'Next match',
        'previous':'Previous match',
        'close':'Close',
        'matchCase':'Match case',
        'wholeWord':'Whole word',
        'regex':'Regular expression',
        'noMatches':'No matches',
        'partial':'Search covers loaded content only',
        'loadFailed':'The code viewer failed to load',
    },
}


class 词典:
    '按语言取文案。没有该语言的词典就回落英文'

    def __init__(自身,语言:str='zh'):
        '记下语言'
        自身.语言=语言 if 语言 in 文案 else 'en'

    def 取(自身,键:str)->str:
        '取一条文案'
        return 文案[自身.语言][键]

    def 换语言(自身,语言:str)->词典:
        '交回换过语言的词典'
        return 词典(语言)
