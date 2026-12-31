'把配置档装成插件树：挂根包含、按数据起树、登记源码段落'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from ....依赖.cordis import 上下文 as 上下文类
lazy from ....依赖.include import 包含插件,应用插件补丁 as 应用条目补丁,读取配置文件,快照配置名,配置文件错误,路径转文件url
lazy from ....依赖.loader import 组,加载器
lazy from ....工具.主目录路径 import 主目录路径工具
lazy from ..异常 import 启动错误
lazy from .诊断 import 启动包含表,审计启动条目
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['解析配置路径','源码段落名','启动数据表','挂载根包含','启动','按数据启动','添加源码段落']

源码段落名='harness:source'
启动数据表={}

def 解析配置路径(配置路径:str,快照模式:str,工作目录:str|None=None)->str:
    '解析要启动的配置。回放时按原扩展名换成 cordis.snapshot.yml 或 cordis.snapshot.json'
    if 工作目录 is None:
        工作目录=os.getcwd()
    绝对=os.path.abspath(os.path.join(工作目录,配置路径))
    if 快照模式!='replay':
        return 绝对
    return os.path.join(os.path.dirname(绝对),快照配置名(os.path.basename(绝对)))

def 挂载根包含(上下文:上下文,绝对配置路径:str,补丁:list|None=None,裸模块基址:object=None)->object:
    '挂上并记住应用启动使用的根 Include 条目'
    if 补丁 is None:
        补丁=[]
    if 裸模块基址 is None:
        上下文.加载器.内建表['include']=包含插件
    else:
        class 宿主根包含插件(包含插件):
            '宿主解析根 Include'
            def 导入(自身,名称:str,获取外层栈:object=None)->object:
                '改写导入'
                说明符=路径转文件url(名称) if os.path.isabs(名称) else 名称
                if 名称.startswith('.') or 名称.startswith('cordis:'):
                    return super().导入(说明符,获取外层栈)
                内部=自身.所属上下文.加载器.内部加载器
                if 内部 is None:
                    return super().导入(说明符,获取外层栈)
                return 内部.import_(说明符,裸模块基址,{})
        上下文.加载器.内建表['include']=宿主根包含插件
    上下文.加载器.内建表['group']=组
    包含配置={'path':路径转文件url(绝对配置路径)}
    if len(补丁)>0:
        包含配置['patches']=list(补丁)
    根条目={'id':'include','name':'cordis:include','config':包含配置}
    包含号=上下文.加载器.创建(根条目)
    加载器对象=上下文.获取服务('加载器',False)
    if 加载器对象 is None:
        return None
    条目=加载器对象.解析(包含号)
    启动包含表[id(上下文)]=条目
    return 条目

def 启动(二进制名:str,绝对配置路径:str,补丁:list|None=None,准备:可调用|None=None,裸模块基址:object=None)->上下文:
    '配置文件在这里读成数据。后面的启动不再知道文件是 YAML 还是 JSON'
    try:
        条目=读取配置文件(绝对配置路径)
    except 配置文件错误 as 错误:
        raise 启动错误(f'{二进制名}：读取配置失败 {绝对配置路径}：{错误.__cause__}') from 错误
    return 按数据启动(二进制名,条目,补丁,准备,裸模块基址,os.path.dirname(绝对配置路径))

def 按数据启动(二进制名:str,条目列表:object,补丁:list|None=None,准备:可调用|None=None,裸模块基址:object=None,基准目录:str|None=None)->上下文:
    '用已经解析好的条目列表启动。条目来自配置文件，读取配置文件只解码，顶层列表在这里核'
    #顶层必须是条目列表。基准网址用目录的 file URL，并带尾斜杠。
    if not isinstance(条目列表,list):
        raise 启动错误(二进制名+': 配置数据的顶层必须是条目列表')
    上下文=上下文类()
    启动日志=[]
    阶段='宿主准备失败'
    try:
        if 基准目录 is None:
            基准目录=os.getcwd()
        基址=路径转文件url(基准目录)
        if not 基址.endswith('/'):
            基址=基址+'/'
        上下文.基准网址=基址
        加载器类=加载器
        上下文.提供服务('dshHomePath',主目录路径工具.主目录路径)
        def 更新观察(纤程:object,配置:object,下一步:可调用):
            'Fiber.update 丢掉重启承诺；在瀑布返回前观察'
            try:
                下一步()
            except Exception as 错误:
                上下文.日志.错误(错误)
                启动日志.append({'ts':0,'name':'internal/update','type':'error','args':(错误,)})
        上下文.监听('internal/update',更新观察,{'全局':True,'前置':True})
        上下文.启动插件(加载器类).等待()

        #宿主准备之后才记底稿。嵌套 include 与 group 仍走内建。
        if 准备 is not None:
            准备(上下文)
        阶段='插件树加载失败'
        启动数据表[id(上下文)]={'条目':条目列表}
        上下文.加载器.内建表['include']=包含插件
        上下文.加载器.内建表['group']=组
        if 裸模块基址 is not None:
            原导入=上下文.加载器.导入
            def 宿主导入(名称:str,外层栈:object=None)->object:
                '非相对名按宿主基址导入'
                if 名称.startswith('.') or 名称.startswith('cordis:'):
                    return 原导入(名称,外层栈)
                内部=上下文.加载器.内部加载器
                if 内部 is None:
                    return 原导入(名称,外层栈)
                return 内部.import_(名称,裸模块基址,{})
            上下文.加载器.导入=宿主导入
        def 记警告(消息:str,*参数:object):
            '补丁跳过时记到日志'
            上下文.日志.警告(消息,*参数)
        组合后条目=应用条目补丁(list(条目列表),list(补丁 or []),记警告)
        加载器对象=上下文.获取服务('加载器',False)
        if 加载器对象 is not None:
            加载器对象.根组.更新(组合后条目)
            加载器对象.等待()
        if 上下文.获取服务('加载器',False) is None:
            return 上下文
        审计启动条目(上下文,二进制名)
        return 上下文
    except Exception as 原因:
        #半棵树拆掉。启动错误附上日志切片，其余包上当前阶段。
        启动数据表.pop(id(上下文),None)
        上下文.纤程.拆除()
        if isinstance(原因,启动错误):
            原因.startup={'configurationPath':基准目录,'messages':启动日志}
            raise 原因
        细节=str(原因)
        最深=原因
        while isinstance(最深,Exception) and 最深.__cause__ is not None:
            最深=最深.__cause__
        栈='' if 最深 is 原因 or not isinstance(最深,Exception) else f'\n{最深}'
        raise 启动错误(f'{二进制名}: {阶段}: {细节}{栈}') from 原因

def 添加源码段落(上下文:上下文,源码根:str)->可调用|None:
    '加一段全局提示词，点名磁盘上的 harness 源码检出'
    系统提示词=上下文.获取服务('systemPrompt',False)
    if 系统提示词 is None:
        return None
    return 系统提示词.段落({
        'name':源码段落名,
        'order':系统提示词.获取段落顺序('HARNESS_SOURCE'),
        'text':'DeepSeek Harness 实现的检出位于 '+源码根+'。检出位置与当前工作目录是分开的值，可能不同；不要从这条路径推断工作目录。用 pwd 确定当前工作目录。只在查看或扩展 DSH 本身时使用这次检出。',
    })
