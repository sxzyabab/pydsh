'''回复 Markdown 压成能读出声的纯文本。

逐行扫，不建语法树：代码块、表格、图片、HTML、公式与脚注不读，
标题、段落与列表项各成一行，强调、链接与行内代码只留文字。
上游用 mdast 解析器，本仓库没有 Markdown 语法后端，所以这里是对同一套规则的直译。
'''
from __future__ import annotations
import re

__all__=['语音文本']

内联公式上限=20#超过这么多码元的行内公式不读，只读短的
块公式=re.compile(r'(?<!\\)\$\$[\s\S]+?(?<!\\)\$\$')#$$ 之间整段是块公式
行内公式=re.compile(r'(?<!\\)\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)')#成对的单美元，按 Pandoc 规则
围栏行=re.compile(r'^\s{0,3}(`{3,}|~{3,})')#围栏代码块的起止
表格分隔行=re.compile(r'^\s*\|?(?:\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$')#表头下一行，至少一个竖线
表格行=re.compile(r'^\s*\|')#表格正文行以竖线开头
标题行=re.compile(r'^\s{0,3}#{1,6}\s+')#ATX 标题
引用行=re.compile(r'^\s{0,3}>\s?')#块引用
无序项=re.compile(r'^\s{0,3}[-*+]\s+')#无序列表项
有序项=re.compile(r'^\s{0,3}\d{1,9}[.)]\s+')#有序列表项
分隔线=re.compile(r'^\s{0,3}([-*_])(?:\s*\1){2,}\s*$')#三个以上的同一符号独占一行
脚注定义=re.compile(r'^\s{0,3}\[\^[^\]]+\]:')#脚注定义整行不读
链接定义=re.compile(r'^\s{0,3}\[[^\]]+\]:')#引用式链接的定义行
图片=re.compile(r'!\[[^\]]*\]\([^)]*\)')#图片整段不读
链接=re.compile(r'\[([^\]]*)\]\([^)]*\)')#行内链接只留文字
引用式链接=re.compile(r'\[([^\]]*)\]\[[^\]]*\]')#引用式链接只留文字
脚注引用=re.compile(r'\[\^[^\]]+\]')#脚注引用只丢标记
行内代码=re.compile(r'(`+)([^`]*)\1')#反引号之间按原样读
强调符=re.compile(r'\*\*|__|~~')#成对的加粗与删除线标记
单星号=re.compile(r'(?<!\*)\*(?!\*)|(?<!\w)_(?!\w)')#斜体标记
转义字面=re.compile(r'\\([!-/:-@\[-`{-~])')#反斜杠后面的 ASCII 标点是字面量
空白行内=re.compile(r'[ \t]+')#同一行里的多个空白压成一个


def _切代码(行:str)->list:
    '一行里的行内代码切成「是代码」与「不是代码」两种片段'
    片段=[]
    上次=0
    for 匹配 in 行内代码.finditer(行):
        片段.append((False,行[上次:匹配.start()]))
        片段.append((True,匹配.group(2)))
        上次=匹配.end()
    片段.append((False,行[上次:]))
    return 片段


def _读公式(匹配:object)->str:
    '短的行内公式按字面读，长的与块公式都不读'
    内容=匹配.group(1)
    if 内容 is None or len(内容)>内联公式上限:
        return ''
    return 内容


def _去标记(片段:str)->str:
    '一段非代码文字里，去掉一切不读出声的标记'
    文本=图片.sub('',片段)
    文本=行内公式.sub(_读公式,文本)
    文本=脚注引用.sub('',文本)
    文本=链接.sub(r'\1',文本)
    文本=引用式链接.sub(r'\1',文本)
    文本=强调符.sub('',文本)
    文本=单星号.sub('',文本)
    文本=转义字面.sub(r'\1',文本)
    return 空白行内.sub(' ',文本)


def _成行(行:str)->str:
    '一行 Markdown 收成一句可读的话；行内代码里的标记原样留着'
    出=[]
    for 是代码,片段 in _切代码(行):
        if 是代码:
            出.append(' '.join(片段.split()))
        else:
            出.append(_去标记(片段))
    return ''.join(出).strip()


def _去围栏(行表:list)->list:
    '围栏代码块整块丢掉，围栏行本身也不读'
    结果=[]
    围栏=None#围栏用的字符，None 表示不在围栏里
    for 行 in 行表:
        匹配=围栏行.match(行)
        if 围栏 is None:
            if 匹配 is not None:
                围栏=匹配.group(1)[0]
            else:
                结果.append(行)
        elif 匹配 is not None and 匹配.group(1)[0]==围栏:
            围栏=None
    return 结果


def _去表格(行表:list)->list:
    '表格整块丢掉：表头、分隔行与随后的竖线行'
    结果=[]
    序号=0
    while 序号<len(行表):
        行=行表[序号]
        下一=行表[序号+1] if 序号+1<len(行表) else ''
        if 表格分隔行.match(下一) is not None:
            if len(结果)>0:
                结果.pop()#表头紧在分隔行之前，一并丢掉
            序号=序号+1
            while 序号<len(行表) and 表格行.match(行表[序号]) is not None:
                序号=序号+1
            continue
        结果.append(行)
        序号=序号+1
    return 结果


def 语音文本(markdown:object)->str:
    '把回复 Markdown 压成一行一块的纯文本；没有可读正文时是空串'
    源='' if markdown is None else str(markdown)
    行表=_去围栏(块公式.sub('',源).split('\n'))
    结果=[]
    for 行 in _去表格(行表):
        if 脚注定义.match(行) is not None or 链接定义.match(行) is not None:
            continue
        if 分隔线.match(行) is not None:
            continue
        文本=标题行.sub('',行)
        文本=引用行.sub('',文本)
        文本=无序项.sub('',文本)
        文本=有序项.sub('',文本)
        文本=_成行(文本)
        if 文本!='':
            结果.append(文本)
    return '\n'.join(结果).strip()
