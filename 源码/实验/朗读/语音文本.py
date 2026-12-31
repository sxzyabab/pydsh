'''回复 Markdown 压成能读出声的纯文本。

逐行扫，不建语法树：代码块、表格、图片、HTML、公式与脚注不读，
标题、段落与列表项各成一行，强调、链接与行内代码只留文字。
上游用 mdast 解析器，本仓库没有 Markdown 语法后端，所以这里是对同一套规则的直译。
'''
from __future__ import annotations
lazy import re

__all__=['语音文本工具']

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


class 语音文本工具:
    '把回复 Markdown 压成能读出声的纯文本'
    @staticmethod
    def 语音文本(markdown:object)->str:
        '把回复 Markdown 压成一行一块的纯文本；没有可读正文时是空串'
        源='' if markdown is None else str(markdown)
        去公式=块公式.sub('',源).split('\n')
        去围栏=[]
        围栏=None#围栏用的字符，None 表示不在围栏里
        for 行 in 去公式:
            匹配=围栏行.match(行)
            if 围栏 is None:
                if 匹配 is not None:
                    围栏=匹配.group(1)[0]
                else:
                    去围栏.append(行)
            elif 匹配 is not None and 匹配.group(1)[0]==围栏:
                围栏=None
        行表=[]
        序号=0
        while 序号<len(去围栏):
            行=去围栏[序号]
            下一=去围栏[序号+1] if 序号+1<len(去围栏) else ''
            if 表格分隔行.match(下一) is not None:
                if len(行表)>0:
                    行表.pop()#表头紧在分隔行之前，一并丢掉
                序号=序号+1
                while 序号<len(去围栏) and 表格行.match(去围栏[序号]) is not None:
                    序号=序号+1
                continue
            行表.append(行)
            序号=序号+1
        结果=[]
        for 行 in 行表:
            if 脚注定义.match(行) is not None or 链接定义.match(行) is not None:
                continue
            if 分隔线.match(行) is not None:
                continue
            文本=标题行.sub('',行)
            文本=引用行.sub('',文本)
            文本=无序项.sub('',文本)
            文本=有序项.sub('',文本)
            出=[]
            片段=[]
            上次=0
            for 匹配 in 行内代码.finditer(文本):
                片段.append((False,文本[上次:匹配.start()]))
                片段.append((True,匹配.group(2)))
                上次=匹配.end()
            片段.append((False,文本[上次:]))
            for 是代码,片段文本 in 片段:
                if 是代码:
                    出.append(' '.join(片段文本.split()))
                else:
                    去图=图片.sub('',片段文本)
                    def 读公式(匹配:object)->str:
                        '短的行内公式按字面读，长的与块公式都不读'
                        内容=匹配.group(1)
                        if 内容 is None or len(内容)>内联公式上限:
                            return ''
                        return 内容
                    去公式文本=行内公式.sub(读公式,去图)
                    去脚注=脚注引用.sub('',去公式文本)
                    去链接=链接.sub(r'\1',去脚注)
                    去引用链接=引用式链接.sub(r'\1',去链接)
                    去强调=强调符.sub('',去引用链接)
                    去斜体=单星号.sub('',去强调)
                    去转义=转义字面.sub(r'\1',去斜体)
                    出.append(空白行内.sub(' ',去转义))
            文本=''.join(出).strip()
            if 文本!='':
                结果.append(文本)
        return '\n'.join(结果).strip()
