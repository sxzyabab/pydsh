'纯读展示：把提供方已解码文本变成有界、带行号的窗口和面向模型的信封'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.值 import 解析数据类,字段
lazy from ..文件系统 import 路径不存在
lazy from ...基础设施.通用工具 import utf8字节数,截断utf8字节

@解析数据类(错误=ValueError)
class 文本行:
    '窗口里的一行正文，带它在文件里的行号'
    行号:int=字段(键名='number',最小值=1)
    文本:str=字段(键名='text')

@数据类(frozen=True)
class 窗口请求:
    '构建窗口的上限。偏移与行数已收成正整数'
    偏移:int
    行数:int
    最大行长:int
    最大字节:int

@数据类(frozen=True)
class 行窗口:
    '扫完的窗口，不含偏移'
    窗口行:tuple
    总行数:int
    已经按字节截断:bool

@数据类(frozen=True)
class 读取展示:
    '交给格式化信封的窗口。未按字节截断时已经按字节截断为 False'
    偏移:int
    窗口行:tuple
    总行数:int
    已经按字节截断:bool=False

@数据类(frozen=True)
class 已校验读窗口:
    '从结果 meta 收窄出的读窗口。语言缺席时是 None'
    路径:str
    偏移:int
    窗口行:tuple
    总行数:int
    语言:str|None=None

读取最大行长=2000#默认单行字符上限
读取最大字节=50*1024#默认窗口50KiB

扩展名语言表=frozendict({
    'ts':'ts','tsx':'tsx','mts':'ts','cts':'ts',
    'js':'js','jsx':'jsx','mjs':'js','cjs':'js',
    'json':'json','jsonc':'json',
    'py':'py','rb':'rb','go':'go','rs':'rs','java':'java',
    'c':'c','h':'c','cc':'cpp','cpp':'cpp','hpp':'cpp','cxx':'cpp',
    'cs':'cs','kt':'kotlin','swift':'swift','php':'php',
    'sh':'sh','bash':'sh','zsh':'sh',
    'yaml':'yaml','yml':'yaml','toml':'toml','ini':'ini',
    'md':'md','markdown':'md','mdx':'mdx',
    'html':'html','htm':'html','css':'css','scss':'scss','less':'less',
    'sql':'sql','xml':'xml','lua':'lua',
})

class 行累加器:
    '扫描中的窗口。窗口行随扫描追加，计数随扫描累加'
    def __init__(自身):
        '从空窗口开始'
        自身.窗口行=[]
        自身.总行数=0
        自身.已用字节=0
        自身.已经按字节截断=False

    @classmethod
    def 新建累加器(类)->行累加器:
        '空窗口。调用方按模块级别名使用'
        return 类()

    def 消费行(自身,原始行:str,请求:窗口请求):
        '还没到窗口、窗口已满或已经按字节截断时只增加总行数'
        自身.总行数+=1
        if 自身.已经按字节截断 or 自身.总行数<请求.偏移 or len(自身.窗口行)>=请求.行数:
            return
        文本=读窗口构建器.截断行(原始行,请求.最大行长)
        字节=读窗口构建器.行字节大小(文本,len(自身.窗口行))
        if 自身.已用字节+字节>请求.最大字节:
            自身.已经按字节截断=True
            return
        自身.窗口行.append(文本行(自身.总行数,文本))
        自身.已用字节+=字节

    def 收尾(自身,请求:窗口请求,展示路径:str)->行窗口:
        'offset 越过文件尾时抛 FS_NOT_FOUND。空文件读第 1 行除外'
        if (not 自身.已经按字节截断) and 请求.偏移>自身.总行数 and not (自身.总行数==0 and 请求.偏移==1):
            raise 路径不存在(f'offset {请求.偏移} 超出「{展示路径}」的范围（共 {自身.总行数} 行）')
        return 行窗口(tuple(自身.窗口行),自身.总行数,自身.已经按字节截断)

class 读窗口构建器:
    '把已解码文本块切成有界、带行号的窗口'

    @staticmethod
    def 截断行(行文本:str,最大行长:int)->str:
        '超过 UTF-8 字节上限时截断并加上说明'
        截断文本=截断utf8字节(行文本,最大行长)
        if 截断文本==行文本:
            return 行文本
        return 截断文本+'...（行已截断到 '+str(最大行长)+' 个字符）'

    @staticmethod
    def 行字节大小(行文本:str,当前行数:int)->int:
        '非首行再加一个换行字节'
        return utf8字节数(行文本)+(1 if 当前行数>0 else 0)

    @staticmethod
    def 去掉回车(行文本:str)->str:
        '按 LF 切开后，行尾可能还留着 CR'
        if 行文本.endswith('\r'):
            return 行文本[0:-1]
        return 行文本

    @staticmethod
    def 构建窗口(块列表:object,请求:窗口请求,展示路径:str)->行窗口:
        '从流式或整文件块建窗口。行和字节有上限，总行数仍扫到文件尾'
        累加器=行累加器()
        行缓冲上限=请求.最大行长+1#多留 1 字节，才能判断这一行被截断
        行缓冲=''
        for 文本块 in 块列表:
            起点=0
            while True:
                换行位置=文本块.find('\n',起点)
                if 换行位置==-1:
                    break
                行缓冲=截断utf8字节(行缓冲+文本块[起点:换行位置],行缓冲上限)
                累加器.消费行(读窗口构建器.去掉回车(行缓冲),请求)
                行缓冲=''
                起点=换行位置+1
            行缓冲=截断utf8字节(行缓冲+文本块[起点:],行缓冲上限)
        if len(行缓冲)>0:#文件不以换行结束
            累加器.消费行(读窗口构建器.去掉回车(行缓冲),请求)
        return 累加器.收尾(请求,展示路径)

class 读取输出格式化工具:
    '模型可见的带行号信封，以及按扩展名给高亮语言'

    @staticmethod
    def 格式化读取输出(展示路径:str,结果:读取展示)->str:
        'OpenCode 风格的带行号信封。字节截断和未读完时，页脚给出下一个 offset'
        窗口行=结果.窗口行
        if len(窗口行)>0:
            末行=窗口行[-1].行号
        else:
            末行=max(0,结果.偏移-1)
        if 结果.已经按字节截断:
            页脚='（输出已达上限。正在显示第 '+str(结果.偏移)+'-'+str(末行)+' 行。用 offset='+str(末行+1)+' 继续。）'
        elif 末行<结果.总行数:
            页脚='（正在显示第 '+str(结果.偏移)+'-'+str(末行)+' 行，共 '+str(结果.总行数)+' 行。用 offset='+str(末行+1)+' 继续。）'
        else:
            页脚='（文件结束，共 '+str(结果.总行数)+' 行）'
        if len(窗口行)>0:
            正文='\n'.join(str(行项.行号)+': '+行项.文本 for 行项 in 窗口行)+'\n\n'+页脚
        else:
            正文=页脚
        return '<path>'+展示路径+'</path>\n<type>file</type>\n<content>\n'+正文+'\n</content>'

    @staticmethod
    def 路径语言(路径:str)->str|None:
        '按扩展名给高亮语言，不区分大小写。点文件和未知扩展名给 None'
        斜杠=路径.rfind('/')
        反斜杠=路径.rfind('\\')
        基名=路径[max(斜杠,反斜杠)+1:]
        点位=基名.rfind('.')
        if 点位<=0:#无扩展名，或文件名以点开头
            return None
        扩展名=基名[点位+1:].lower()
        if 扩展名 in 扩展名语言表:
            return 扩展名语言表[扩展名]
        return None

class 读窗口元数据工具:
    '从工具结果的呈现元数据收回读窗口。元数据是线协议白名单，畸形时给 None'

    @staticmethod
    def 从元数据读取窗口(元数据:object)->已校验读窗口|None:
        '现场或回放 meta 收成读窗口。畸形或行号不递增时返回 None'
        if not isinstance(元数据,dict):
            return None
        if 'path' not in 元数据 or 'offset' not in 元数据 or 'lines' not in 元数据 or 'totalLines' not in 元数据:
            return None
        路径=元数据['path']
        偏移=元数据['offset']
        窗口行=元数据['lines']
        总行数=元数据['totalLines']
        语言=元数据['lang'] if 'lang' in 元数据 else None
        if (not isinstance(路径,str)) or isinstance(总行数,bool) or type(总行数) is not int or isinstance(偏移,bool) or type(偏移) is not int:
            return None
        if 偏移<1:
            return None
        if 总行数<0:
            return None
        if (not isinstance(窗口行,list)) or (not all(读窗口元数据工具.是否文本行(窗口行项) for 窗口行项 in 窗口行)):
            return None
        if 语言 is not None and not isinstance(语言,str):
            return None
        上一行号=偏移-1
        行列表=[]
        for 窗口行项 in 窗口行:
            行号=窗口行项['number']
            if 行号<=上一行号 or 行号>总行数:#行号必须严格递增，且不超过总行数
                return None
            上一行号=行号
            行列表.append(文本行.解析({'number':窗口行项['number'],'text':窗口行项['text']}))#只取声明键，保持旧 从原始 忽略未知键的语义
        return 已校验读窗口(路径,偏移,tuple(行列表),总行数,语言)

    @staticmethod
    def 是否文本行(行记录:object)->bool:
        'number 必须是从 1 起的整数，text 必须是字符串'
        if not isinstance(行记录,dict):
            return False
        if 'number' not in 行记录 or 'text' not in 行记录:
            return False
        行号=行记录['number']
        文本=行记录['text']
        if isinstance(行号,bool) or type(行号) is not int or 行号<1:#bool 是 int 的子类
            return False
        return isinstance(文本,str)
