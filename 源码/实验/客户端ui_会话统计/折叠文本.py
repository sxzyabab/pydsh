'折叠前的文本与参数归整：截断、短路径、行差与工具提示'
from __future__ import annotations
lazy import json
lazy import re

__all__=[
    '编辑正文上限','参数上限',
    '截断','短路径','参数对象','有界文本','原始参数','行数','行差',
    '编辑增量','工具提示','是代码模式','调用参数',
]

编辑正文上限=8000
参数上限=2000
代码模式名=re.compile(r'^run_?code$',re.I)


def 截断(文本:object,上限:int)->str|None:
    '收成一行，并限制长度'
    if not isinstance(文本,str):
        return None
    值=re.sub(r'\s+',' ',文本.strip())
    if 值=='':
        return None
    if len(值)<=上限:
        return 值
    return 值[:上限-1]+'…'


def 短路径(值:str|None)->str|None:
    '只留最后两段。完整路径对格子没有用'
    if 值 is None or 值=='':
        return None
    段=[段名 for 段名 in re.split(r'[\\/]',值) if 段名!='']
    if len(段)<=2:
        return 值
    return '/'.join(段[-2:])


def 参数对象(原始:object)->dict|None:
    '工具参数收成字段表。代码模式可以是已经解析的对象'
    if isinstance(原始,dict):
        return 原始
    if not isinstance(原始,str) or 原始=='':
        return None
    try:
        解析=json.loads(原始)
    except Exception:
        return None
    if isinstance(解析,dict):
        return 解析
    return None


def 有界文本(文本:str,上限:int)->dict:
    '保留前若干字符，并标出是否被截'
    if 文本=='':
        return {'text':None,'truncated':False}
    if len(文本)<=上限:
        return {'text':文本,'truncated':False}
    return {'text':文本[:上限],'truncated':True}


def 原始参数(原始:object)->str|None:
    '检查器用的参数文本。结构化的先收成字符串'
    if isinstance(原始,str):
        return 有界文本(原始,参数上限)['text']
    if 原始 is None:
        return None
    try:
        return 有界文本(json.dumps(原始,ensure_ascii=False,separators=(',',':')),参数上限)['text']
    except Exception:
        return None


def 行数(文本:str)->int:
    '空串是零行。末尾换行不再多算一行'
    if 文本=='':
        return 0
    行=1
    for 字 in 文本:
        if 字=='\n':
            行=行+1
    if 文本[-1]=='\n':
        return 行-1
    return 行


def 取格(值列:list,下标:int)->int:
    '下标由外层循环保证'
    return 值列[下标]


def 公共子序列长度(左:list,右:list)->int:
    '最长公共子序列的长度。一行滚动，两侧不超过四百行'
    宽=len(右)+1
    上一=[0]*宽
    当前=[0]*宽
    行号=1
    while 行号<=len(左):
        列号=1
        while 列号<=len(右):
            上=取格(上一,列号)
            左格=取格(当前,列号-1)
            if 左[行号-1]==右[列号-1]:
                当前[列号]=取格(上一,列号-1)+1
            else:
                当前[列号]=上 if 上>左格 else 左格
            列号=列号+1
        上一,当前=当前,上一
        下标=0
        while 下标<宽:
            当前[下标]=0
            下标=下标+1
        行号=行号+1
    return 取格(上一,len(右))


def 行差(之前:str,之后:str)->dict:
    '一次替换真正增加和删除的行'
    左=[] if 之前=='' else 之前.split('\n')
    右=[] if 之后=='' else 之后.split('\n')
    if len(左)==0:
        return {'added':len(右),'removed':0}
    if len(右)==0:
        return {'added':0,'removed':len(左)}
    if len(左)>400 or len(右)>400:
        return {
            'added':max(0,len(右)-len(左)),
            'removed':max(0,len(左)-len(右)),
        }
    公共=公共子序列长度(左,右)
    return {'added':len(右)-公共,'removed':len(左)-公共}


def 挑选(参数:dict,键列:tuple)->str|None:
    '按键顺序取第一个字符串'
    for 字段名 in 键列:
        字段值=参数.get(字段名)
        if isinstance(字段值,str):
            return 字段值
    return None


def 编辑增量(名称:object,原始:object)->dict|None:
    '编辑或写入的行差。这种工具没有该度量时为空'
    if 名称 not in ('edit','write','apply_patch'):
        return None
    参数=参数对象(原始)
    if 参数 is None:
        return None
    if 名称=='write':
        内容=挑选(参数,('content','text','file_text'))
        if 内容 is None:
            return None
        return {
            'added':行数(内容),
            'removed':0,
            'before':None,
            'after':有界文本(内容,编辑正文上限)['text'],
        }
    旧文=挑选(参数,('old_string','old_str','old'))
    新文=挑选(参数,('new_string','new_str','new'))
    if 旧文 is None and 新文 is None:
        return None
    差=行差('' if 旧文 is None else 旧文,'' if 新文 is None else 新文)
    return {
        'added':差['added'],
        'removed':差['removed'],
        'before':有界文本('' if 旧文 is None else 旧文,编辑正文上限)['text'],
        'after':有界文本('' if 新文 is None else 新文,编辑正文上限)['text'],
    }


def 挑非空(参数:dict,键列:tuple)->str|None:
    '按键顺序取第一个非空白字符串'
    for 字段名 in 键列:
        字段值=参数.get(字段名)
        if isinstance(字段值,str) and 字段值.strip()!='':
            return 字段值.strip()
    return None


def 工具提示(名称:object,原始:object)->str|None:
    '短说明：文件、模式、命令，或第一个值得点名的参数'
    参数=参数对象(原始)
    if 参数 is None:
        return None
    #读、写、改只点出文件
    if 名称 in ('read','write','edit'):
        return 截断(短路径(挑非空(参数,('file_path','path','file'))),34)
    #搜索点出模式，有包含再附上
    if 名称 in ('grep','glob'):
        模式=挑非空(参数,('pattern',))
        if 模式 is None:
            return None
        包含=挑非空(参数,('include',))
        if 包含 is None:
            return 截断(模式,34)
        return 截断(模式+' ('+包含+')',34)
    #命令优先用说明，否则用第一行
    if 名称 in ('pwsh','shell','bash'):
        说明=挑非空(参数,('description',))
        if 说明 is None:
            说明=挑非空(参数,('command',)) or ''
        return 截断(说明.split('\n')[0],30)
    #抓取去掉协议，搜索只用查询词
    if 名称=='web_fetch':
        网址=挑非空(参数,('url',))
        if 网址 is None:
            return None
        return 截断(re.sub(r'^https?://','',网址),34)
    if 名称=='web_search':
        return 截断(挑非空(参数,('query',)),30)
    if 名称 in ('run_code','RunCode','runCode'):
        return 截断(挑非空(参数,('description',)),34)
    #其余取第一个值得点名的参数
    return 截断(挑非空(参数,('description','query','path','file_path','provider','method','name')),30)


def 是代码模式(名称:object)->bool:
    '这个名字是不是代码模式的运行器'
    return isinstance(名称,str) and 代码模式名.search(名称) is not None


def 调用参数(名称:object,原始:object)->dict:
    '原生调用和代码模式派发共用的参数字段'
    增量=编辑增量(名称,原始)
    if 增量 is None:
        return {
            'hint':工具提示(名称,原始),
            'added':None,
            'removed':None,
            'before':None,
            'after':None,
            'args':原始参数(原始),
        }
    return {
        'hint':工具提示(名称,原始),
        'added':增量['added'],
        'removed':增量['removed'],
        'before':增量['before'],
        'after':增量['after'],
        'args':原始参数(原始),
    }
