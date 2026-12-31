'插件详情文档的选择：显示语言里 locale 的 meta.detail 指向的 Markdown，否则是包的 README；以及文档旁边的图片'
from __future__ import annotations
lazy import json
lazy import posixpath#图片路径按 POSIX 折叠，不随宿主分隔符变化
lazy import re#模块层编译一次
lazy from urllib.parse import unquote_to_bytes
lazy from typing import Literal,TypedDict
lazy from .文件 import 详情无效,详情路径工具,详情文件

__all__=[
    '语言链','包文档工具','包文档','读包文档','详情图片',
]

语言标识=re.compile(r'^[a-z]{2,8}(?:-[a-z0-9]{1,8})*\Z',re.ASCII)
地区名=re.compile(r'^([a-z]{2,3})-([a-z]{2})\Z',re.ASCII)
方案=re.compile(r'^[A-Za-z][A-Za-z\d+.-]*:',re.ASCII)
markdown后缀=re.compile(r'\.(?:md|markdown)\Z',re.ASCII|re.IGNORECASE)
前导物料=re.compile(r'^---\r?\n.*?\r?\n---[ \t]*(?:\r?\n|\Z)',re.ASCII|re.DOTALL)
查询片段=re.compile(r'[?#].*\Z',re.ASCII|re.DOTALL)
百分号坏=re.compile(r'%(?![0-9A-Fa-f]{2})',re.ASCII)
#缺席必须和 JSON null 分开
未提供=object()

图片类型=frozendict({
    '.png':'image/png',
    '.jpg':'image/jpeg',
    '.jpeg':'image/jpeg',
    '.gif':'image/gif',
    '.webp':'image/webp',
    '.avif':'image/avif',
    '.svg':'image/svg+xml',
})

def 语言链(语言:str)->list:
    '文档选用的语言：该语言、每个更短的前缀，然后是英文。不是语言 id 时抛出'
    标识=语言.lower()
    if 语言标识.fullmatch(标识) is None:
        raise ValueError('Not a language id: '+语言)#原文保留，调用方按这句比对
    段=标识.split('-')
    链=[]
    下标=0
    while 下标<len(段):
        链.append('-'.join(段[:len(段)-下标]))
        下标+=1
    链.append('en')
    结果=[]
    for 项 in 链:
        if 项 not in 结果:
            结果.append(项)
    return 结果

class 包文档工具:
    '把 Markdown 字节解成文本，去掉字节顺序标记和开头的 YAML front matter'

    @staticmethod
    def 取markdown(字节:bytes)->str:
        '把 Markdown 解成 UTF-8 文本，去掉字节顺序标记和开头的 YAML front matter'
        文本=字节.decode('utf-8',errors='replace')
        if 文本.startswith('\ufeff'):
            文本=文本[1:]
        return 前导物料.sub('',文本,count=1)

class 包文档(TypedDict):
    '一份包的详情文档'
    origin:Literal['locale','readme']#locale 是 meta.detail 指向的文件，readme 是包的 README
    path:str#文档在文件来源里的 / 分隔路径
    markdown:str#取markdown 解码后的文本

def 读包文档(文件:详情文件,目录:str,语言表:list,最大字节:int,信号:object)->包文档|None:
    '读包的详情文档：语言链上第一个 meta.detail 指向的 Markdown，否则 README。两者都没有时没有返回'
    详情=None
    for 语言 in 语言表:
        名称集=[]
        匹配=地区名.fullmatch(语言)
        if 匹配 is None:
            地区=语言
        else:
            地区=匹配.group(1)+'-'+匹配.group(2).upper()
        for 名 in (语言,地区):
            if 名 not in 名称集:
                名称集.append(名)
        找到=None
        for 名 in 名称集:
            路径=详情路径工具.拼接路径(目录,'locale/'+名+'.json')
            字节=文件.读取(路径,最大字节,信号)
            if 字节 is None:
                continue
            try:
                解析=json.loads(字节.decode('utf-8',errors='replace'))#对齐 TextDecoder 的替换
            except json.JSONDecodeError as 错误:
                raise 详情无效(路径+': '+str(错误)) from 错误
            if type(解析) is dict and 'meta' in 解析:
                元=解析['meta']
            else:
                元=未提供
            if type(元) is dict and 'detail' in 元:
                详情值=元['detail']
            else:
                详情值=未提供
            if 详情值 is 未提供:
                路径详情=None
            else:
                #不合法时的原因串保持规则原文，调用方按这句比对
                if not isinstance(详情值,str) or 详情值.strip()=='':
                    raise 详情无效(路径+': meta.detail'+' must be a non-empty string')
                if '\\' in 详情值 or 方案.match(详情值) is not None:
                    raise 详情无效(路径+': meta.detail'+' must be a relative path inside the package')
                for 段 in 详情值.split('/'):
                    if 段=='' or 段=='.' or 段=='..':
                        raise 详情无效(路径+': meta.detail'+' must be a relative path inside the package')
                if markdown后缀.search(详情值) is None:
                    raise 详情无效(路径+': meta.detail'+' must name a Markdown file')
                路径详情=详情值
            if 路径详情 is not None:
                找到=路径详情
                break
            #这份 locale 在，但没有详情：不再试同一语言的另一种大小写
            break
        if 找到 is not None:
            详情=找到
            break
    if 详情 is not None:
        路径=详情路径工具.拼接路径(目录,详情)
        字节=文件.读取(路径,最大字节,信号)
        if 字节 is None:
            raise 详情无效(f'{路径}，由 meta.detail 指定，不存在')
        return {'origin':'locale','path':路径,'markdown':包文档工具.取markdown(字节)}
    自述=文件.读自述(目录,最大字节,信号)
    if 自述 is None:
        return None
    return {'origin':'readme','path':自述['path'],'markdown':包文档工具.取markdown(自述['bytes'])}

def 详情图片(文档:str,写成:str)->dict|None:
    '解析文档写出的图片目标。相对该文档；以 / 开头则相对文件根。查询和片段忽略。坏目标、跑出根或其他类型没有返回'
    try:
        文本=查询片段.sub('',写成)
        if 百分号坏.search(文本) is not None:
            raise ValueError('百分号转义损坏')
        try:
            解码=unquote_to_bytes(文本).decode('utf-8')
        except UnicodeDecodeError as 错误:
            raise ValueError('百分号转义损坏') from 错误
    except ValueError:
        return None
    if '\\' in 解码 or '\0' in 解码:
        return None
    if 解码.startswith('/'):
        合并=解码[1:]
    else:
        合并=posixpath.join(posixpath.dirname(文档),解码)
    路径=posixpath.normpath(合并)
    if 路径=='.' or 路径.startswith('../') or 路径=='..' or posixpath.isabs(路径):
        return None
    媒体=图片类型.get(posixpath.splitext(路径)[1].lower())
    if 媒体 is None:
        return None
    return {'path':路径,'mediaType':媒体}
