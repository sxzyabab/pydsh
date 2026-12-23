from __future__ import annotations
import threading
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.工具 import 聚合错误
from ...依赖.schemastery import 字符串字段,列表字段,字典字段,任意字段,数字字段
from ...语言服务器.语言服务器 import 语言服务器提供方非法,语言服务器已拆除,扩展语言项
from ...工具.超时 import 定时器延迟上限毫秒
from .宿主 import 规范化工作区,读取宿主源
from .实例 import 语言服务器实例,实例规格
from ...子进程.子进程 import 进程环境
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...文件系统.文件系统 import 文件系统
    from ..语言服务器 import 语言服务器提供方查询
    from .宿主 import 宿主工作区,宿主源
from . import (
    内容长度帧,
    成帧,
    翻译,
    连接,
    宿主,
    实例,
    异常,
)

__all__=[
    '包名','语言服务器标准输入插件','配置模式','本地语言服务器提供方',
]

包名='@deepseek-ai/dsh-lsp-stdio'

本地服务器配置模式={
    'command':字符串字段(可空=False),
    'args':列表字段(字符串字段(),默认值=[]),
    'env':字典字段(键值结构=(字符串字段(),字符串字段()),默认值={}),
    'extensionToLanguage':字典字段(键值结构=(字符串字段(),字符串字段()),可空=False),
    'initializationOptions':任意字段(默认值=None),
    'configuration':任意字段(默认值=None),
    'maxMessageBytes':数字字段(默认值=16000000),
    'maxStderrBytes':数字字段(默认值=1000000),
    'maxDocumentBytes':数字字段(默认值=4000000),
    'shutdownTimeoutMs':数字字段(最大=定时器延迟上限毫秒,默认值=5000),
    'killGraceMs':数字字段(最大=定时器延迟上限毫秒,默认值=2000),
}

配置模式={
    'servers':字典字段(字典结构=本地服务器配置模式,可空=False),
}


@数据类(frozen=True)
class 本地服务器配置:
    '一条已校验的本地语言服务器配置'
    命令:str
    参数:tuple
    环境:object
    扩展到语言:tuple
    初始化选项:object
    配置:object
    最大消息字节:int
    最大标准错误字节:int
    最大文档字节:int
    关闭超时毫秒:int
    终止宽限毫秒:int

    @classmethod
    def 从原始(类,提供方标识:str,原始:object)->本地服务器配置:
        'schema 填过默认值后，再拒绝非正整数与会被钳位的定时器'
        if type(原始) is not dict:
            raise 语言服务器提供方非法(f'语言服务器标准输入: 服务器「{提供方标识}」配置必须是对象')
        断言定时器(提供方标识,'shutdownTimeoutMs',原始['shutdownTimeoutMs'])
        断言定时器(提供方标识,'killGraceMs',原始['killGraceMs'])
        断言正整数(提供方标识,'maxStderrBytes',原始['maxStderrBytes'])
        断言正整数(提供方标识,'maxMessageBytes',原始['maxMessageBytes'])
        断言正整数(提供方标识,'maxDocumentBytes',原始['maxDocumentBytes'])
        扩展表=原始['extensionToLanguage']
        扩展列表=[]
        for 扩展名,语言标识 in 扩展表.items():
            扩展列表.append(扩展语言项(扩展名,语言标识))
        参数=tuple(原始['args'] if 'args' in 原始 else ())
        环境=原始['env'] if 'env' in 原始 else {}
        return 类(
            原始['command'],参数,环境,tuple(扩展列表),
            原始['initializationOptions'] if 'initializationOptions' in 原始 else None,
            原始['configuration'] if 'configuration' in 原始 else None,
            原始['maxMessageBytes'],原始['maxStderrBytes'],原始['maxDocumentBytes'],
            原始['shutdownTimeoutMs'],原始['killGraceMs'],
        )


def 汇总拆除失败(失败列表:list,消息:str)->object:
    '等每一项兄弟都结算之后，才把拆除失败交出去。单次失败原样返回，多次失败聚合，没有失败返回 None'
    if len(失败列表)==1:
        return 失败列表[0]
    if len(失败列表)>1:
        return 聚合错误(失败列表,消息)
    return None

def 断言定时器(提供方标识:str,名称:str,整数值:object):
    '拒绝会被 Node 钳位、而不是按配置调度的定时器值。排除布尔'
    if isinstance(整数值,bool) or isinstance(整数值,int) is False or 整数值<1 or 整数值>定时器延迟上限毫秒:
        raise 语言服务器提供方非法(f'语言服务器标准输入: servers.{提供方标识}.{名称} 必须是不超过 {定时器延迟上限毫秒} 的正整数')

def 断言正整数(提供方标识:str,名称:str,整数值:object):
    '加载时拒绝非正或非整数配置值。排除布尔'
    if isinstance(整数值,bool) or isinstance(整数值,int) is False or 整数值<1:
        raise 语言服务器提供方非法(f'语言服务器标准输入: servers.{提供方标识}.{名称} 必须是正整数')

class 本地语言服务器提供方:
    '池化的通用提供方：每个规范工作区一个服务器进程，按需创建'
    def __init__(自身,提供方标识:str,文件系统:文件系统,配置:本地服务器配置,可执行:str,拉起器:可调用):
        '记下身份、扩展映射、文件系统与拉起器'
        自身.标识=提供方标识
        自身.扩展到语言=配置.扩展到语言
        自身.文件系统=文件系统
        自身.配置=配置
        自身.可执行=可执行
        自身.拉起器=拉起器
        自身.实例表={}
        自身.队列表={}
        自身.已拆除=False
        自身.飞行=set()#进行中查询的结束门，拆除要等它们
        自身.锁=threading.Lock()#和拆除互斥

    def 是否已拆除(自身)->bool:
        '读取拆除标志'
        return 自身.已拆除

    def 查询(自身,请求:语言服务器提供方查询)->object:
        '新查询在拆除后拒绝。已经进门的查询做到结束。返回查询结果'
        结束门=threading.Event()
        with 自身.锁:
            if 自身.是否已拆除():
                raise 语言服务器已拆除('语言服务器标准输入提供方已拆除')
            自身.飞行.add(结束门)
        try:
            工作区=规范化工作区(自身.文件系统,请求.工作区根)
            工作区键=工作区.目标.目标键
            def 执行生命周期()->object:
                '读源、打开、查询、关闭'
                源=读取宿主源(自身.文件系统,请求.文件路径,工作区,自身.配置.最大文档字节)
                实例=自身.获取实例(工作区键,工作区)
                try:
                    return 实例.查询(请求,源)
                except Exception as 错误:
                    #进程自己停了就等它退出再丢槽，不发 shutdown
                    if 实例.已死:
                        实例.连接.关闭完成.wait()
                        实例.连接.等待进程树退出()
                        自身.若当前则驱逐(工作区键,实例)
                    if not 实例.是传输失败(错误):
                        raise 错误
                    if 自身.是否已拆除():#拆除后不再拉起替换进程
                        raise 错误
                    新实例=自身.获取实例(工作区键,工作区)
                    return 新实例.查询(请求,源)#传输失败时透明重试一次
            return 自身.入队(工作区键,执行生命周期)
        finally:
            结束门.set()
            with 自身.锁:
                自身.飞行.discard(结束门)

    def 入队(自身,工作区键:str,运行:可调用)->object:
        '为一个规范工作区串行化一次完整查询生命周期。运行在调用线程执行，返回它的结果'
        with 自身.锁:
            工作区锁=自身.队列表[工作区键] if 工作区键 in 自身.队列表 else None
            if 工作区锁 is None:
                工作区锁=threading.Lock()
                自身.队列表[工作区键]=工作区锁
        with 工作区锁:
            return 运行()

    def 获取实例(自身,工作区键:str,工作区:宿主工作区)->语言服务器实例:
        '返回或同步发布某个规范工作区的那一个实例'
        with 自身.锁:
            既有实例=自身.实例表[工作区键] if 工作区键 in 自身.实例表 else None
            if 既有实例 is not None:
                return 既有实例
            新建实例=自身.创建实例(工作区)
            自身.实例表[工作区键]=新建实例
            return 新建实例

    def 若当前则驱逐(自身,工作区键:str,实例:语言服务器实例):
        '仅当槽里仍是这个实例时才丢掉'
        with 自身.锁:
            if 工作区键 in 自身.实例表 and 自身.实例表[工作区键] is 实例:#后来换上的实例不动
                del 自身.实例表[工作区键]

    def 创建实例(自身,工作区:宿主工作区)->语言服务器实例:
        '组装实例规格并创建（握手惰性开始）'
        规格=实例规格(
            自身.可执行,自身.配置.参数,工作区.规范路径,工作区.文件网址,
            自身.配置.环境,自身.配置.配置,自身.配置.初始化选项,
            自身.配置.最大消息字节,自身.配置.最大标准错误字节,
            自身.配置.关闭超时毫秒,自身.配置.终止宽限毫秒,
        )
        return 语言服务器实例(规格,自身.拉起器)

    def 拆除全部(自身):
        '挡住新查询，等已经在跑的查询自己结束，再拆服务器。有失败则在全部结束后抛出'
        with 自身.锁:
            自身.已拆除=True
            待等=list(自身.飞行)#查询结束会改飞行，先复制
        for 结束门 in 待等:
            结束门.wait()
        with 自身.锁:
            活着=list(自身.实例表.values())
            自身.实例表.clear()
        失败列表=[]
        for 实例 in 活着:
            try:#一个失败不挡住其余
                实例.拆除()
            except Exception as 错误:
                失败列表.append(错误)
        with 自身.锁:
            自身.队列表.clear()
        失败=汇总拆除失败(失败列表,'语言服务器标准输入实例拆除失败')
        if 失败 is not None:
            raise 失败

class 语言服务器标准输入插件:
    '注册已配置的 stdio 语言服务器提供方。加载时解析每一个可执行文件，再发布任何提供方'
    依赖=['fs','lsp','subprocess']
    Config=配置模式

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '解析可执行并登记提供方'
        上下文=自身.上下文
        配置=自身.配置值
        服务器表=配置['servers'] if 配置 is not None and 'servers' in 配置 else {}
        条目表=list(服务器表.items()) if isinstance(服务器表,dict) else []
        if len(条目表)==0:
            raise 语言服务器提供方非法('语言服务器标准输入: servers 至少要有一台服务器')
        查找列表=[]
        #注册前并行解析。校验中途失败也要等已经发出的解析
        try:
            for 提供方标识,原始配置 in 条目表:
                if str(提供方标识).strip()=='':
                    raise 语言服务器提供方非法('语言服务器标准输入: 服务器标识必须是非空字符串')
                服务器配置=本地服务器配置.从原始(提供方标识,原始配置)
                查找={'完成':threading.Event(),'提供方':None,'错误':None}
                查找列表.append(查找)
                def 执行解析(标识:str=提供方标识,配置值:本地服务器配置=服务器配置,查找结果:dict=查找):
                    '解析可执行并构造提供方'
                    try:
                        查找环境=None if 配置值.环境 is None else 进程环境.从原始(配置值.环境)
                        可执行=上下文.subprocess.解析可执行文件(配置值.命令,查找环境,None)
                        def 拉起(规格:object)->object:
                            '子进程拉起器'
                            return 上下文.subprocess.启动(规格)
                        查找结果['提供方']=本地语言服务器提供方(标识,上下文.fs,配置值,可执行,拉起)
                    except Exception as 错误:
                        查找结果['错误']=错误
                    查找结果['完成'].set()
                threading.Thread(target=执行解析,daemon=True).start()
        except Exception as 错误:
            for 查找 in 查找列表:
                查找['完成'].wait()
            raise 错误
        提供方列表=[]
        首错=None
        for 查找 in 查找列表:
            查找['完成'].wait()
            if 查找['错误'] is not None and 首错 is None:#只保留第一份解析失败
                首错=查找['错误']
            elif 查找['提供方'] is not None:
                提供方列表.append(查找['提供方'])
        if 首错 is not None:
            raise 首错
        def 挂注册()->可调用:
            '逐个注册，失败则回滚已发布的'
            拆除器列表=[]
            try:
                for 提供方 in 提供方列表:
                    拆除器列表.append(上下文.lsp.注册提供方(提供方))
            except Exception as 错误:
                for 拆除 in reversed(拆除器列表):#后登记的先拆
                    拆除()
                raise 错误
            def 拆除全部():
                '先卸路由，再等提供方进程自己退出'
                for 拆除 in reversed(拆除器列表):
                    拆除()
                失败列表=[]
                for 提供方 in 提供方列表:
                    try:#一个失败不挡住其余
                        提供方.拆除全部()
                    except Exception as 错误:
                        失败列表.append(错误)
                失败=汇总拆除失败(失败列表,'语言服务器标准输入提供方拆除失败')
                if 失败 is not None:
                    raise 失败
            return 拆除全部
        上下文.副作用(挂注册,'lsp-stdio.registerProviders')

default=语言服务器标准输入插件
