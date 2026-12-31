'语法扩展登记：共享高亮、中日韩友好强调、数学兼容、文件链与本地图'
from __future__ import annotations
lazy import re
lazy import unicodedata
lazy from urllib.parse import unquote as 百分号解码
lazy from ...品牌与图标 import 文件类型分类#按路径判是否图片

__all__=[#仅中文公开名
    '启动语法名','惰性语法名','语言别名','语言登记',
    '中日韩扩展','文件链工具',
]

启动语法名=('typescript','shellscript','json')

惰性语法名=(#read 卡片扩展语法 id
    'python','ruby','go','rust','java','c','cpp','csharp','kotlin','swift',
    'php','yaml','toml','ini','markdown','mdx','html','css','scss','less','sql','xml','lua',
)

语言别名={#围栏/扩展名别名 → 语法 id
    'typescript':'typescript','ts':'typescript','tsx':'typescript',
    'javascript':'typescript','js':'typescript','jsx':'typescript',
    'shellscript':'shellscript','bash':'shellscript','sh':'shellscript',
    'shell':'shellscript','zsh':'shellscript',
    'json':'json','jsonc':'json',
    'py':'python','python':'python',
    'rb':'ruby','ruby':'ruby',
    'go':'go',
    'rs':'rust','rust':'rust',
    'java':'java','c':'c','cpp':'cpp',
    'cs':'csharp','csharp':'csharp',
    'kotlin':'kotlin','swift':'swift','php':'php',
    'yaml':'yaml','yml':'yaml','toml':'toml','ini':'ini',
    'md':'markdown','markdown':'markdown','mdx':'mdx',
    'html':'html','css':'css','scss':'scss','less':'less',
    'sql':'sql','xml':'xml','lua':'lua',
}


class 语言登记:
    '围栏语言与共享高亮语法的对照'
    @staticmethod
    def 语法提示(语言:object)->str|None:
        '围栏语言收成语法 id。没有登记则 None'
        if 语言 is None:
            return None
        return 语言别名.get(str(语言).lower())

    @staticmethod
    def 支持高亮(语言:object)->bool:
        '这个语言提示能不能走共享高亮'
        return 语言登记.语法提示(语言) is not None


class 中日韩扩展:
    '中日韩字符判定与两条 micromark 扩展的构造名'
    @staticmethod
    def 是中日韩字符(码:object)->bool:
        '码点属于汉字、平假名、片假名、谚文或注音'
        if not isinstance(码,int) or 码<0:
            return False
        if 0x3400<=码<=0x4DBF or 0x4E00<=码<=0x9FFF or 0xF900<=码<=0xFAFF:
            return True
        if 0x3040<=码<=0x30FF:
            return True
        if 0xAC00<=码<=0xD7AF:
            return True
        if 0x3100<=码<=0x312F:
            return True
        return False

    @staticmethod
    def 中日韩可关闭(前一个:object,后一个:object,标记数:object)->bool:
        '两个以上星号，前一个是标点，后一个是中日韩字符，就可以关闭强调'
        if not isinstance(标记数,int) or 标记数<2:
            return False
        if not isinstance(前一个,str) or 前一个=='':
            return False
        if not unicodedata.category(前一个).startswith('P'):
            return False
        return 中日韩扩展.是中日韩字符(后一个)

    @staticmethod
    def 中日韩友好强调()->dict:
        '星号强调在中日韩标点后仍可关闭。micromark 扩展对象不在这棵树里，这里登记构造名'
        return {'text':{'asterisk':'cjkFriendlyAttention'}}

    @staticmethod
    def 数学兼容()->dict:
        'TeX 反斜杠定界符和同一行的双美元块。micromark 不在这棵树里，这里只交出要登记的构造名'
        return {
            'flow':{
                'backslash':'backslashMathFlow',
                'dollar':'sameLineDollarMathFlow',
            },
            'text':{'backslash':'backslashMathText'},
            '定界':(
                ('\\(','\\)'),
                ('\\[','\\]'),
                ('$$','$$'),
            ),
        }


控制字符=re.compile(r'[\u0000-\u001f\u007f]')
双斜杠=re.compile(r'^[\\/]{2}')#UNC
盘符=re.compile(r'^[a-z]:[\\/]',re.ASCII|re.IGNORECASE)#Windows 盘符
方案=re.compile(r'^[a-z][a-z\d+.-]*:',re.ASCII|re.IGNORECASE)#URL scheme
行片段=re.compile(r'^L([1-9]\d*)(?:-L([1-9]\d*))?\Z')#L起[-L止]

_本地图=re.compile(
    r'^!\[([^\]\n]*)\]\(((?:\/(?!\/)|\.{1,2}\/|[a-z]:[\\/])[^\n<>()[\]"\']+\.[a-z\d]+)\)$',
    re.IGNORECASE|re.UNICODE,
)#整段 image 语法


class 文件链工具:
    '本地 Markdown 文件目标与可选 GitHub 行片段'
    @staticmethod
    def 解析文件链(值:str)->dict|None:
        '解码本地 Markdown 文件目标与可选 GitHub 行片段；非法则 None'
        井=值.find('#')
        目标=值 if 井<0 else 值[:井]
        if '?' in 目标:
            return None
        try:
            路径=百分号解码(目标)
        except (UnicodeError,ValueError):
            return None
        if 路径=='' or 控制字符.search(路径) is not None:
            return None
        if 双斜杠.search(路径) is not None:
            return None
        if 方案.search(路径) is not None and 盘符.search(路径) is None:
            return None
        if 井<0:
            return {'path':路径}
        片段=值[井+1:]
        匹配=行片段.match(片段)
        if 匹配 is None:
            return None
        行=int(匹配.group(1))
        止=行 if 匹配.group(2) is None else int(匹配.group(2))
        if 止<行:
            return None
        return {'path':路径,'line':行}

    @staticmethod
    def 恢复本地图(根:object,原文:str)->object:
        '原文未转义、整段只有一张带空格的本地图才改。'

        def 访问(节点:object):
            '深度优先：段落命中则改写，否则下钻 children'
            类型=节点.get('type') if isinstance(节点,dict) else getattr(节点,'type',None)
            子表=节点.get('children') if isinstance(节点,dict) else getattr(节点,'children',None)
            if 类型=='paragraph' and isinstance(子表,list) and len(子表)==1:
                子=子表[0]
                子型=子.get('type') if isinstance(子,dict) else getattr(子,'type',None)
                位置=子.get('position') if isinstance(子,dict) else getattr(子,'position',None)
                值=子.get('value') if isinstance(子,dict) else getattr(子,'value',None)
                if 子型=='text' and 位置 is not None and isinstance(值,str):
                    起=位置.get('start',{}) if isinstance(位置,dict) else getattr(getattr(位置,'start',None),'offset',None)
                    止=位置.get('end',{}) if isinstance(位置,dict) else getattr(getattr(位置,'end',None),'offset',None)
                    起偏=起.get('offset') if isinstance(起,dict) else 起
                    止偏=止.get('offset') if isinstance(止,dict) else 止
                    if 起偏 is not None and 止偏 is not None and 原文[起偏:止偏]==值:
                        匹配=_本地图.match(值)
                        if 匹配 is not None:
                            路径=匹配.group(2)
                            if ' ' in 路径 and 文件类型分类.分类文件类型(路径)=='image':
                                图={'type':'image','alt':匹配.group(1),'url':路径,'position':位置}
                                if isinstance(节点,dict):
                                    节点['children']=[图]
                                else:
                                    节点.children=[图]
            elif isinstance(子表,list):
                for 子 in 子表:
                    访问(子)
        访问(根)
        return 根

