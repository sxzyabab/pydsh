'技能是对象。YAML 正文和会话消息到了各自的边界才变成文档'
from __future__ import annotations
import math,re
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from .异常 import 技能定义非法

技能名模式=re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*\Z',re.ASCII)
捆绑技能排名=600
运行时排名=250
运行时提供方名='runtime'
技能调用来源种类='skill-invocation'
技能调用形态='instructions'

def 是否技能名(名:object)->bool:
    '公开技能名是 kebab-case'
    return isinstance(名,str) and 技能名模式.fullmatch(名) is not None

def 转义属性(值:str)->str:
    '标签属性里的文本'
    return 值.replace('&','&amp;').replace('"','&quot;').replace('<','&lt;')

def 转义文本(值:str)->str:
    '标签正文里的文本'
    return 值.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

def _校验调用(调用:技能调用策略|None,主题:str):
    '调用策略必须带两个布尔；运行时登记允许先不给'
    if 调用 is None:
        return
    if not isinstance(调用,技能调用策略):
        raise TypeError(主题+' 的调用策略不是对象')
    if not isinstance(调用.模型可调用,bool):
        raise TypeError(主题+' 的 invocation.modelInvocable 不是布尔')
    if not isinstance(调用.用户可调用,bool):
        raise TypeError(主题+' 的 invocation.userInvocable 不是布尔')

@数据类
class 技能调用策略:
    '模型面与用户面是否可调用'
    模型可调用:bool
    用户可调用:bool

@数据类
class 目录基址:
    '本地目录基址'
    路径:str

    def 协议(自身)->dict:
        '工具结果里的目录基址'
        return {'kind':'directory','path':自身.路径}

    def 提示(自身,转义:可调用)->list:
        '面向模型的两行'
        return [
            '此技能的基目录：'+转义(自身.路径),
            '使用此技能提到的相对路径之前，先相对基目录解析。只在需要时加载所引用的资源。',
        ]

@数据类
class 网址基址:
    'URL 基址'
    网址:str

    def 协议(自身)->dict:
        '工具结果里的网址基址'
        return {'kind':'url','url':自身.网址}

    def 提示(自身,转义:可调用)->list:
        '面向模型的两行'
        return [
            '此技能的基 URL：'+转义(自身.网址),
            '使用此技能提到的相对 URL 之前，先相对基 URL 解析。只在需要时加载所引用的资源。',
        ]

@数据类
class 不透明基址:
    '不透明资源描述'
    描述:str

    def 协议(自身)->dict:
        '工具结果里的不透明基址'
        return {'kind':'opaque','description':自身.描述}

    def 提示(自身,转义:可调用)->list:
        '面向模型的两行'
        return [
            '此技能的资源：'+转义(自身.描述),
            '只在需要时加载所引用的资源。',
        ]

@数据类
class 技能:
    '一份技能。摘要不带正文、排名、定位器；候选带排名和定位器；定义带正文'
    技能名:str
    描述:str
    调用:object=None
    来源:str=''
    提供方名:str=''
    正文:str=None
    何时使用:str=None
    路径:str=None
    资源基址:object=None
    元数据:object=None
    排名:object=None
    定位器:object=None

    def 可给模型(自身)->bool:
        '模型目录与加载器是否包含'
        return 自身.调用 is not None and 自身.调用.模型可调用 is True

    def 可给用户(自身)->bool:
        '面向人的命令是否包含'
        return 自身.调用 is not None and 自身.调用.用户可调用 is True

    def 摘要(自身)->技能:
        '目录用的那一份'
        return 技能(
            技能名=自身.技能名,
            描述=自身.描述,
            调用=自身.调用,
            来源=自身.来源,
            提供方名=自身.提供方名,
            何时使用=自身.何时使用,
            路径=自身.路径,
            资源基址=自身.资源基址,
        )

    def 作为候选(自身,排名:int|float)->技能:
        '运行时定义包成候选，定位器就是定义本身'
        return 替换(自身,排名=排名,定位器=自身,正文=None)

    def 渲染(自身)->str:
        '规范 skill_content 块，工具结果和用户显式调用共用'
        if 自身.资源基址 is None:
            提示=[
                '此技能的资源由提供方「'+转义文本(自身.提供方名)+'」管理。',
                '只在需要时加载所引用的资源。',
            ]
        else:
            提示=自身.资源基址.提示(转义文本)
        行=[
            '<skill_content name="'+转义属性(自身.技能名)+'">',
            '<skill_resources>',
        ]
        行.extend(提示)
        行.extend([
            '</skill_resources>',
            '',
            '<skill_instructions>',
            '' if 自身.正文 is None else 自身.正文,
            '</skill_instructions>',
            '</skill_content>',
        ])
        return '\n'.join(行)

    def 工具结果(自身)->dict:
        'skill 工具的输出字段'
        结果={'name':自身.技能名,'provider':自身.提供方名,'content':自身.正文}
        if 自身.资源基址 is not None:
            结果['resourceBase']=自身.资源基址.协议()
        return 结果

    def 校验运行时(自身):
        '登记前检查名、描述和可选调用策略'
        if not 是否技能名(自身.技能名):
            raise 技能定义非法('非法技能名 "'+str(自身.技能名)+'"')
        if 自身.描述 is None or len(自身.描述)==0:
            raise 技能定义非法('技能 "'+自身.技能名+'" 需要描述')
        if not isinstance(自身.来源,str) or len(自身.来源)==0:
            raise 技能定义非法('技能 "'+自身.技能名+'" 需要来源')
        _校验调用(自身.调用,'runtime skill "'+自身.技能名+'"')

    def 校验候选(自身,提供方名:str):
        '提供方列出的候选'
        if not isinstance(自身.技能名,str):
            raise TypeError('技能提供方 "'+提供方名+'" 返回了非字符串技能名')
        if not 是否技能名(自身.技能名):
            raise 技能定义非法('技能提供方 "'+提供方名+'" 返回了非法技能名 "'+自身.技能名+'"')
        if not isinstance(自身.描述,str):
            raise TypeError('技能提供方 "'+提供方名+'" 返回的技能 "'+自身.技能名+'" 描述不是字符串')
        if len(自身.描述)==0:
            raise 技能定义非法('技能提供方 "'+提供方名+'" 返回的技能 "'+自身.技能名+'" 缺少描述')
        _校验调用(自身.调用,'skill provider "'+提供方名+'" returned skill "'+自身.技能名+'"')
        if 自身.何时使用 is not None and not isinstance(自身.何时使用,str):
            raise TypeError('技能提供方 "'+提供方名+'" 返回的技能 "'+自身.技能名+'" 的 whenToUse 不是字符串')
        if not isinstance(自身.来源,str):
            raise TypeError('技能提供方 "'+提供方名+'" 返回的技能 "'+自身.技能名+'" 的 source 不是字符串')
        排名=自身.排名
        if isinstance(排名,bool) or not isinstance(排名,(int,float)) or not math.isfinite(排名):
            raise 技能定义非法('技能提供方 "'+提供方名+'" 返回的技能 "'+自身.技能名+'" 排名非法')
        if not isinstance(自身.提供方名,str):
            raise TypeError('技能提供方 "'+提供方名+'" 返回的技能 "'+自身.技能名+'" 的 provider 不是字符串')
        if 自身.提供方名!=提供方名:
            raise 技能定义非法('技能提供方 "'+提供方名+'" 返回的技能 "'+自身.技能名+'" 声称属于提供方 "'+自身.提供方名+'"')
        if 自身.路径 is not None and not isinstance(自身.路径,str):
            raise TypeError('技能提供方 "'+提供方名+'" 返回的技能 "'+自身.技能名+'" 的 path 不是字符串')

    def 校验定义(自身):
        '加载后的正文'
        if not isinstance(自身.技能名,str):
            raise TypeError('已加载技能名必须是字符串')
        if not 是否技能名(自身.技能名):
            raise 技能定义非法('已加载技能名非法 "'+自身.技能名+'"')
        if not isinstance(自身.描述,str):
            raise TypeError('已加载技能 "'+自身.技能名+'" 的 description 必须是字符串')
        if len(自身.描述)==0:
            raise 技能定义非法('已加载技能 "'+自身.技能名+'" 需要描述')
        _校验调用(自身.调用,'loaded skill "'+自身.技能名+'"')
        if 自身.何时使用 is not None and not isinstance(自身.何时使用,str):
            raise TypeError('已加载技能 "'+自身.技能名+'" 的 whenToUse 必须是字符串')
        if not isinstance(自身.来源,str):
            raise TypeError('已加载技能 "'+自身.技能名+'" 的 source 必须是字符串')
        if not isinstance(自身.提供方名,str):
            raise TypeError('已加载技能 "'+自身.技能名+'" 的 provider 必须是字符串')
        if not isinstance(自身.正文,str):
            raise TypeError('已加载技能 "'+自身.技能名+'" 的 content 必须是字符串')
        if 自身.路径 is not None and not isinstance(自身.路径,str):
            raise TypeError('已加载技能 "'+自身.技能名+'" 的 path 必须是字符串')

@数据类
class 查找选项:
    '一次列出或加载：工作目录、观察作用域'
    工作目录:object=None
    作用域:object=None

@数据类
class 技能提供方观察:
    '这一次列出的候选，以及发现是否完整'
    候选:list
    完整:bool

@数据类
class 技能目录快照:
    '已排序摘要，以及发现是否在稳定修订内完成'
    技能列表:list
    完整:bool

@数据类
class 提供方控制:
    '这一次注册的失效回调'
    使失效:object

class 技能提供方:
    '一种技能来源。列出返回技能提供方观察，获取返回技能或 None'
    def __init__(自身,名:str):
        '记下在注册表里的名字'
        自身.名=名

    def 列出(自身,选项:查找选项|None)->技能提供方观察:
        '列出当前查找下的候选，必须返回技能提供方观察'
        raise NotImplementedError('技能提供方.列出')

    def 获取(自身,候选:技能,选项:查找选项|None)->技能|None:
        '按候选加载正文；已经不可加载则 None'
        raise NotImplementedError('技能提供方.获取')

__all__=[
    '是否技能名','转义文本','捆绑技能排名','运行时排名','运行时提供方名',
    '技能调用来源种类','技能调用形态',
    '技能调用策略','目录基址','网址基址','不透明基址','技能',
    '查找选项','技能提供方观察','技能目录快照','提供方控制','技能提供方',
]
