'统计详情里的调用块：原始参数、行差、文件与结果正文'
from __future__ import annotations
lazy import json,re
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,pre,span
lazy from .格式 import 格式毫秒,格式词数
lazy from .用量 import 是数
lazy from .样式_统计 import 样式模块
lazy from .表格件 import 块元,空块,拦住,色调类名

__all__=[
    '代码行上限','差异行上限','美化参数','拆行','行差异','文件内容',
    '放代码','放调用体','放调用块',
]

代码行上限=400
差异行上限=300


def 美化参数(参数:str)->str:
    '能解析就缩进两格，否则原样'
    try:
        return json.dumps(json.loads(参数),indent=2,ensure_ascii=False)
    except Exception:
        return 参数


def 拆行(文本:str)->list:
    '空串没有行'
    if 文本=='':
        return []
    return 文本.split('\n')


def 行差异(之前:str|None,之后:str|None)->list:
    '不同的行标加减，相同的行留在原地。超限就整侧展示'
    左=拆行('' if 之前 is None else 之前)
    右=拆行('' if 之后 is None else 之后)
    #超过行数上限就整侧标成删除和新增
    if len(左)>差异行上限 or len(右)>差异行上限:
        代码行=[{'sign':'−','text':文} for 文 in 左]
        代码行.extend({'sign':'+','text':文} for 文 in 右)
        return 代码行
    #在行数上限内，按最长公共子序列把相同行留在原地
    宽=len(右)+1
    对照表={}
    上一行=0
    行号=1
    while 行号<=len(左):
        左格=0
        列号=1
        while 列号<=len(右):
            上=对照表.get(上一行+列号,0)
            斜=对照表.get(上一行+列号-1,0)
            if 左[行号-1]==右[列号-1]:
                格子长度=斜+1
            else:
                格子长度=上 if 上>左格 else 左格
            对照表[行号*宽+列号]=格子长度
            左格=格子长度
            列号=列号+1
        上一行=行号*宽
        行号=行号+1
    代码行=[]
    行号=len(左)
    列号=len(右)
    while 行号>0 and 列号>0:
        左行=左[行号-1]
        右行=右[列号-1]
        if 左行==右行:
            代码行.append({'sign':' ','text':左行})
            行号=行号-1
            列号=列号-1
        elif 对照表.get((行号-1)*宽+列号,0)>=对照表.get(行号*宽+列号-1,0):
            代码行.append({'sign':'−','text':左行})
            行号=行号-1
        else:
            代码行.append({'sign':'+','text':右行})
            列号=列号-1
    while 行号>0:
        代码行.append({'sign':'−','text':左[行号-1]})
        行号=行号-1
    while 列号>0:
        代码行.append({'sign':'+','text':右[列号-1]})
        列号=列号-1
    代码行.reverse()
    return 代码行


def 文件内容(文本:object)->dict|None:
    'read 结果里的 path 和 content'
    if not isinstance(文本,str):
        return None
    开=文本.find('<content>')
    关=文本.rfind('</content>')
    if 开<0 or 关<0 or 关<开:
        return None
    路径匹配=re.search(r'<path>([\s\S]*?)</path>',文本)
    正文=文本[开+len('<content>'):关]
    if 正文.startswith('\n'):
        正文=正文[1:]
    路径=None
    if 路径匹配 is not None:
        路径=(路径匹配.group(1) or '').strip()
    return {'path':路径,'body':正文}


def 放代码(行列:list,换行:bool)->object:
    '等宽行。超过上限只画前面，并写明总数'
    显示=行列[:代码行上限] if len(行列)>代码行上限 else 行列
    子=[]
    for 代码行 in 显示:
        号=代码行['sign']
        类='diffAdd' if 号=='+' else 'diffDel' if 号=='−' else 'codeLine'
        子.append(span(
            {'data-dsh-css':样式模块,'class':类},
            代码行['text'] if 号==' ' else 号+' '+代码行['text'],
        ))
    if len(显示)<len(行列):
        子.append(span(
            {'data-dsh-css':样式模块,'class':'blockEmpty'},
            f'只显示前 {格式词数(len(显示))} 行，共 {格式词数(len(行列))} 行',
        ))
    return pre({'data-dsh-css':样式模块,'class':'code codeWrap' if 换行 else 'code'},*子)


def 放调用体(调用:object,换行:bool,原始:object)->list:
    '原始参数、行差、文件或结果正文'
    #开了原始视图且有参数时，只画美化后的 JSON
    if 原始 and 调用.参数 is not None:
        代码行=[{'sign':' ','text':文} for 文 in 拆行(美化参数(调用.参数))]
        return [
            div({'data-dsh-css':样式模块,'class':'blockSub'},'原始参数'),
            放代码(代码行,True),
        ]
    #改写类有前后文就画行差
    if 调用.名称 in ('edit','write','apply_patch'):
        代码行=行差异(调用.之前,调用.之后)
        if len(代码行)>0:
            return [
                div({'data-dsh-css':样式模块,'class':'blockSub'},'改动对比'),
                放代码(代码行,换行),
            ]
    #read 能拆出路径和正文就按文件画，行首行号去掉
    文件=文件内容(调用.正文) if 调用.名称=='read' else None
    if 文件 is not None:
        代码行=[]
        for 文 in 文件['body'].split('\n'):
            代码行.append({'sign':' ','text':re.sub(r'^\s*\d+:\s?','',文)})
        路径=文件['path'] if 文件['path'] else '文件'
        return [
            div(
                {'data-dsh-css':样式模块,'class':'blockSub'},
                路径+' · '+f'{格式词数(len(代码行))} 行',
            ),
            放代码(代码行,换行),
        ]
    #没有正文给空态；截断时先写这里只留了多少字符
    if 调用.正文 is None:
        return [空块('这条调用没有留下正文')]
    子=[]
    if 调用.截断 is True:
        子.append(div(
            {'data-dsh-css':样式模块,'class':'blockSub'},
            f'内容过长，这里只保留了前 {格式词数(len(调用.正文))} 字符',
        ))
    代码行=[{'sign':' ','text':文} for 文 in 拆行(调用.正文)]
    子.append(放代码(代码行,换行))
    return 子


def 放调用块(调用:object,换行:bool,原始:object,切原始:可调用,交互:dict)->object:
    '一次调用的头和正文'
    #头上先放工具名、目标、字符行数耗时和失败
    头子=[span(
        {'data-dsh-css':样式模块,'class':'toolName '+色调类名(调用.名称)},
        调用.名称 if 调用.名称 is not None else '?',
    )]
    if 调用.提示 is not None:
        头子.append(span({'data-dsh-css':样式模块,'class':'blockHint'},' '+调用.提示))
    元数据=[]
    if 是数(调用.字符):
        元数据.append(f'{格式词数(调用.字符)} 字符')
    if 是数(调用.行数):
        元数据.append(f'{格式词数(调用.行数)} 行')
    if 是数(调用.毫秒):
        元数据.append(格式毫秒(调用.毫秒))
    if len(元数据)>0:
        头子.append(块元(' · '+' · '.join(元数据)))
    if 调用.错误 is True:
        头子.append(span(
            {'data-dsh-css':样式模块,'class':'failPill','title':'该步有 1 次工具调用返回错误结果'},
            '失败 1',
        ))
    #有参数才给原始 JSON 开关
    if 调用.参数 is not None:
        def 点击_原文按钮(事件:object|None=None):
            '切到或切回原始 JSON'
            拦住(事件)
            切原始()

        头子.append(button(
            {
                'data-dsh-css':样式模块,
                'class':'chipOn' if 原始 else 'chip',
                'type':'button',
                'title':'查看原始 JSON 参数',
                'aria-pressed':'true' if 原始 else 'false',
                '被点击时':点击_原文按钮,
            },
            '{}',
        ))
    #复制值优先原始参数，否则正文，再退回前后文
    回退='\n'.join(段 for 段 in (调用.之前 or '',调用.之后 or '') if 段!='')
    if 原始 and 调用.参数 is not None:
        复制值=美化参数(调用.参数)
    else:
        复制值=调用.正文 if 调用.正文 is not None else 回退
    标识=调用.调用标识
    键=标识 if 标识 != None else str(id(调用))
    if 复制值!='' and 交互['可复制']:
        def 点击_复制按钮(事件:object|None=None,键:object=键,复制值:str=复制值):
            '写进这一页的剪贴板并显示反馈'
            拦住(事件)
            交互['复制'](键,复制值)

        头子.append(button(
            {
                'data-dsh-css':样式模块,
                'class':'copy',
                'type':'button',
                'title':'复制这段正文',
                '被点击时':点击_复制按钮,
            },
            交互['复制反馈'](键),
        ))
    #头和调用体合成一块
    return div(
        {'data-dsh-css':样式模块,'class':'block'},
        div({'data-dsh-css':样式模块,'class':'blockHead'},*头子),
        *放调用体(调用,换行,原始),
    )
