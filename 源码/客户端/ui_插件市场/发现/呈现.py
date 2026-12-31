'发现页的查询和展示。界面句子不在这里'
from __future__ import annotations
lazy import datetime
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import urlparse

__all__=[
    '初始查询','带文本','已声明查询','显示声明','呈现版本','来源事实','索引标签','条目标题','格式日期','可安装',
]

初始查询={'text':'','category':None,'labels':[],'sort':{'kind':'index'}}

def 带文本(查询:dict,文本:str)->dict:
    '空文本写成字之后，索引序改成相关序。字清空后相关序回到索引序。已经选过的序保持'
    原先空白=查询['text'].strip()==''
    现在空白=文本.strip()==''
    排序=查询['sort']
    if 原先空白 and 现在空白 is not True and 排序.get('kind')=='index':
        排序={'kind':'relevance'}
    elif 现在空白 and 排序.get('kind')=='relevance':
        排序={'kind':'index'}
    return {'text':文本,'category':查询['category'],'labels':查询['labels'],'sort':排序}

def 已声明查询(查询:dict,元数据:dict)->dict:
    '丢掉索引不再声明的分类、标签和排序键。没变就返回原查询'
    分类表=元数据.get('categories') or {}
    标签表=元数据.get('labels') or {}
    排序键表=元数据.get('sortKeys') or {}
    分类=查询['category']
    if 分类 is not None and 分类 not in 分类表:
        分类=None
    标签=[]
    for 项 in 查询['labels']:
        if 项 in 标签表:
            标签.append(项)
    排序=查询['sort']
    if 排序.get('kind')=='key' and 排序.get('id') not in 排序键表:
        排序={'kind':'index'}
    未变=分类==查询['category'] and len(标签)==len(查询['labels']) and 排序 is 查询['sort']
    if 未变:
        return 查询
    return {'text':查询['text'],'category':分类,'labels':标签,'sort':排序}

def 取中文文本(值:object)->str|None:
    '索引里的本地化文本取中文。字符串原样，其余无显示文本'
    if isinstance(值,str):
        return 值
    if isinstance(值,dict) and isinstance(值.get('zh'),str):
        return 值['zh']
    return None


@数据类(frozen=True)
class 声明项:
    '按标题排好的标识、显示标题和原声明'
    标识:object
    标题:object
    声明:object


def 显示声明(声明表:dict)->list:
    '按标题码点，再按标识排列'
    列=[]
    for 标识,声明 in 声明表.items():
        列.append(声明项(
            标识=标识,
            标题=取中文文本(声明['title']) or '',
            声明=声明,
        ))
    def 排序键(项:声明项)->tuple:
        '标题在前，标识在后'
        return (项.标题,项.标识)
    列.sort(key=排序键)
    return 列

def 呈现版本(条目:dict)->dict:
    '默认版本。没有兼容的默认版本时用列表里的第一个'
    for 版本 in 条目['versions']:
        if 版本['version']==条目['defaultVersion']:
            return 版本
    return 条目['versions'][0]


@数据类(frozen=True)
class 来源项:
    '一条来源事实的种类和显示值'
    种类:str
    显示值:object


def 来源事实(名称:str,版本:dict)->list:
    'npm 给出包和注册表。Git 给出仓库、完整提交和目录'
    来源=版本['source']
    if 来源['type']=='npm':
        列=[来源项(种类='package',显示值=名称+'@'+版本['version'])]
        if 来源.get('registry') is not None:
            列.append(来源项(种类='registry',显示值=来源['registry']))
        return 列
    列=[
        来源项(种类='repository',显示值=来源['url']),
        来源项(种类='commit',显示值=来源['commit']),
    ]
    if 来源.get('path') is not None:
        列.append(来源项(种类='directory',显示值=来源['path']))
    return 列

def 索引标签(索引:dict)->str:
    '读到标题用标题。否则用主机。解析不了的地址按原文'
    if 索引.get('title') is not None:
        return 取中文文本(索引['title']) or 索引['url']
    网址=索引['url']
    解析=urlparse(网址)
    if 解析.scheme!='' and 解析.netloc!='':
        return 解析.netloc
    return 网址

def 条目标题(条目:dict)->str:
    '没有中文标题时用包名'
    if 条目.get('title') is None:
        return 条目['name']
    return 取中文文本(条目['title']) or 条目['name']

def 格式日期(时间戳:object,样式:object)->str:
    '中文用年月日。时间戳单位是秒'
    时刻=datetime.datetime.fromtimestamp(时间戳,datetime.timezone.utc)
    return str(时刻.year)+'年'+str(时刻.month)+'月'+str(时刻.day)+'日'

def 可安装(兼容:dict)->bool:
    '兼容，或者已经有豁免'
    return 兼容.get('compatible') is True or 兼容.get('exempted') is True
