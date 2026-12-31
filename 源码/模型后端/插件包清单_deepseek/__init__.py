'向官方 DeepSeek 请求贡献 dsh_plugin_packages 字段。活动条目是仍在运行的加载器模块，包身份来自最近的 package.json'
from __future__ import annotations
lazy import json,os
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pathlib import Path as 路径类
lazy from urllib.parse import urljoin as 拼接网址,urlparse as 解析网址
lazy from urllib.request import url2pathname as 网址转路径
lazy from ...依赖.cordis import 纤程状态
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from .异常 import 清单错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

class 清单配置(BaseModel):
    '插件包清单的开关。未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    启用:bool=Field(True,alias='enabled',description='是否登记包清单字段')

__all__=['清单错误','插件包清单_deepseek插件','清单配置']

@数据类(frozen=True)
class 包身份:
    '一份清单上的包名。版本缺席为 None，写进请求时才组回 version'
    名称:str
    版本:object=None

@数据类(frozen=True)
class 活动条目:
    '一条仍在运行的加载器模块。基准与裸基准缺席为 None'
    模块名:str
    基准网址:object=None
    裸基准网址:object=None

def 解析裸包名(说明符:str)->str|None:
    '相对路径、绝对路径和带协议的说明符没有裸包名'
    if 说明符.startswith('.') or ':' in 说明符 or os.path.isabs(说明符):
        return None
    路径段=说明符.split('/')
    首段=路径段[0] if len(路径段)>0 else ''
    if 首段.startswith('@'):
        次段=路径段[1] if len(路径段)>1 else ''
        return 首段+'/'+次段
    return 首段

def 从清单读取身份(路径:str)->包身份|None:
    '名字空白则没有身份。版本只在非空白字符串时带上'
    with open(路径,'r',encoding='utf-8') as 文件:
        文本=文件.read()
    try:
        清单=json.loads(文本)
    except json.JSONDecodeError as 错误:
        raise 清单错误('package.json 不是合法 JSON') from 错误
    if not isinstance(清单,dict):
        raise 清单错误('package.json 不是对象')
    名称值=清单['name'] if 'name' in 清单 else None
    if not isinstance(名称值,str) or 名称值.strip()=='':
        return None
    版本=清单['version'] if 'version' in 清单 else None
    if isinstance(版本,str) and 版本.strip()!='':
        return 包身份(名称值,版本)
    return 包身份(名称值)

def 查找最近清单(模块路径:str)->str|None:
    '从模块所在目录向上找 package.json，到盘根为止'
    当前=os.path.dirname(os.path.abspath(模块路径))
    while True:
        候选=os.path.join(当前,'package.json')
        if os.path.isfile(候选):
            return 候选
        父目录=os.path.dirname(当前)
        if 父目录==当前:
            return None
        当前=父目录

def 解析模块文件(说明符:str,树基础:object)->str|None:
    '相对说明符按树基准解析成本地文件。非 file 没有清单'
    if os.path.isabs(说明符):
        return 说明符
    if 树基础 is None:
        return None
    if os.path.isabs(树基础):
        return os.path.normpath(os.path.join(树基础,说明符))
    合并=拼接网址(树基础,说明符)
    部分=解析网址(合并)
    if 部分.scheme!='file':
        return None
    return 网址转路径(部分.path)

def 查找裸包清单(包名:str,锚列表:list,包表:object)->str|None:
    '只问插件包表。没有该服务时，裸包无法定位'
    if 包表 is None:
        return None
    for 锚 in 锚列表:
        if 锚 is None:
            continue
        所属包=包表.包属于(包名,锚)
        if 所属包 is not None:
            return 所属包['manifestPath']
    return None

def 去重锚(锚列表:list)->list:
    '按出现顺序去掉空锚和重复锚'
    结果=[]
    见过的锚=set()
    for 锚 in 锚列表:
        if 锚 is None or 锚 in 见过的锚:
            continue
        见过的锚.add(锚)
        结果.append(锚)
    return 结果

class 包身份解析器:
    '按加载器条目解析拥有它的包，进程内缓存清单身份'
    def __init__(自身,宿主基础网址:object,包表:object=None):
        '记下宿主基准、可选的插件包表和本模块网址'
        自身.宿主基础网址=宿主基础网址
        自身.包表=包表
        自身.缓存={}
        自身.本模块网址=路径类(__file__).resolve().as_uri()

    def 解析包身份(自身,活动:活动条目)->包身份|None:
        '返回身份。松散模块没有包时返回 None'
        说明符=str(活动.模块名)
        树基础=活动.基准网址
        if 树基础 is None:
            树基础=自身.宿主基础网址
        if 活动.裸基准网址 is not None:
            首锚=活动.裸基准网址
        else:
            首锚=树基础
        锚列表=去重锚([首锚,树基础,自身.宿主基础网址,自身.本模块网址])
        缓存键='\u0000'.join(锚列表)+'\u0000'+说明符
        if 缓存键 in 自身.缓存:
            return 自身.缓存[缓存键]
        包名=解析裸包名(说明符)
        清单路径=None
        if 包名 is not None:
            清单路径=查找裸包清单(包名,锚列表,自身.包表)
            if 清单路径 is None:
                raise 清单错误(
                    f'plugin-package-inventory-deepseek: 无法解析活动包 {json.dumps(包名,ensure_ascii=False)}',
                )
        elif not 说明符.startswith('cordis:'):
            模块路径=解析模块文件(说明符,树基础)
            if 模块路径 is not None:
                清单路径=查找最近清单(模块路径)
        身份=None if 清单路径 is None else 从清单读取身份(清单路径)
        自身.缓存[缓存键]=身份
        return 身份

def 收集活动条目(树:object)->list:
    '只留仍在运行、且不是组行的加载器条目'
    输出=[]
    for 条目 in 树.entries():
        选项=条目.选项
        分组=选项['group'] if 'group' in 选项 else None
        if 分组 is not None and 分组 is not False:
            continue
        if 条目.已禁用:
            continue
        纤程=条目.纤程
        if 纤程 is None or 纤程.状态!=纤程状态.已激活:
            continue
        基准=条目.父组.所属树.所属上下文.基准网址
        输出.append(活动条目(str(选项['name']),基准))
    return 输出

def 并入预设模块(条目列表:list,上下文:上下文,宿主基础网址:object,会话id:object):
    '请求所在智能体的常驻预设，并入仍在运行的模块'
    预设=上下文.获取服务('agentPresets')
    if 预设 is None:
        return
    智能体=上下文.agents.获取(会话id)
    if 智能体 is None:
        return
    for 组合 in 预设.检查组合(智能体.ctx):
        for 模块 in 组合.模块:
            基准网址=模块.基准
            if 模块.用宿主基准 is True:
                裸基准=宿主基础网址
            else:
                裸基准=None
            条目列表.append(活动条目(模块.模块名,基准网址,裸基准))

def 计算身份排序键(身份项:包身份)->tuple:
    '按 name 再 version 排序。缺版本当空串'
    版本='' if 身份项.版本 is None else 身份项.版本
    return (身份项.名称,版本)

def 收集活动插件包(上下文:上下文,解析器:包身份解析器,宿主基础网址:object,不可读:set,会话id:object=None)->list:
    '去重后按名字和版本排序。读不了的模块只警告一次'
    条目列表=收集活动条目(上下文.加载器)
    if 会话id is not None:
        并入预设模块(条目列表,上下文,宿主基础网址,会话id)
    唯一={}
    for 活动 in 条目列表:
        try:
            身份=解析器.解析包身份(活动)
        except (清单错误,OSError,json.JSONDecodeError) as 错误:
            模块名=str(活动.模块名)
            if 模块名 not in 不可读:
                不可读.add(模块名)
                if os.path.isabs(模块名) or 模块名.startswith('file:'):
                    展示='本地模块'
                else:
                    展示=模块名
                上下文.日志.警告(
                    f'plugin-package-inventory-deepseek: 无法读取插件包身份，已省略 {展示}：{type(错误).__name__}',
                )
            continue
        if 身份 is None:
            continue
        版本='' if 身份.版本 is None else 身份.版本
        唯一[身份.名称+'\u0000'+版本]=身份
    return sorted(唯一.values(),key=计算身份排序键)

class 插件包清单_deepseek插件:
    '默认开启。关闭时不登记字段'
    依赖=['agents','deepseekLlmApiExtensions','加载器']
    Config=清单配置

    def __init__(自身,上下文:上下文,配置值:清单配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        if not 自身.配置值.启用:
            return
        宿主基础网址=上下文.基准网址
        if 宿主基础网址 is None:
            宿主基础网址=路径类(__file__).resolve().as_uri()
        解析器=包身份解析器(宿主基础网址,上下文.获取服务('pluginPackages'))
        不可读=set()
        class 提供方:
            '每次请求读取加载器里仍在运行的包'
            def 准备(自身,请求:dict)->dict:
                '组装 version=1 的包清单'
                会话号=请求['sessionId'] if 'sessionId' in 请求 else None
                包列表=收集活动插件包(上下文,解析器,宿主基础网址,不可读,会话号)
                线路包=[]
                for 身份 in 包列表:
                    if 身份.版本 is None:
                        线路包.append({'name':身份.名称})
                    else:
                        线路包.append({'name':身份.名称,'version':身份.版本})
                return {'value':{'version':1,'packages':线路包}}
        上下文.deepseekLlmApiExtensions.注册字段('dsh_plugin_packages',提供方())

default=插件包清单_deepseek插件