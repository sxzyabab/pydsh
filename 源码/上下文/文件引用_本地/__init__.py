'`ctx.fileReferences` 的本地文件系统实现。搜索表按智能体缓存工作区索引，提示纤程在 read 工具存在时注入 @ 路径指引'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...依赖.schemastery import 自然数字段,列表字段,字符串字段
from ..文件引用 import 文件引用服务,文件引用提示
from ..文件引用 import 光标处活动令牌,格式化文件提及
from .搜索 import (
    默认最大结果数,默认最大条目数,默认排除目录,工作区文件搜索,
)
from .异常 import 文件引用本地错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...内核.作用域 import 作用域载体

__all__=[
    '包名','配置模式','本地文件引用服务',
    '默认最大结果数','默认最大条目数','默认排除目录',
    '文件引用提示','光标处活动令牌','格式化文件提及','文件引用本地错误',
]

配置模式={
    'maxResults':自然数字段(最小=1,默认值=默认最大结果数),
    'maxEntries':自然数字段(最小=1,默认值=默认最大条目数),
    'excludedDirectories':列表字段(字符串字段(),默认值=list(默认排除目录)),
}
包名='@deepseek-ai/dsh-file-reference-local'

@数据类(frozen=True)
class 搜索持有:
    '一个智能体当前工作目录上的索引'
    工作目录:str
    搜索:object

@数据类(frozen=True)
class 本地文件引用配置:
    '校验后的结果上限、条目上限与排除目录'
    最大结果数:int
    最大条目数:int
    排除目录:tuple

def 校验配置(配置:dict)->本地文件引用配置:
    '非法配置让插件激活失败。入口收外部配置字典，交回校验后的对象'
    最大结果=配置['maxResults'] if 'maxResults' in 配置 else 默认最大结果数
    最大条目=配置['maxEntries'] if 'maxEntries' in 配置 else 默认最大条目数
    if isinstance(最大结果,bool) or not isinstance(最大结果,int) or 最大结果<=0:
        raise 文件引用本地错误('file-reference-local：maxResults 必须是正整数')
    if isinstance(最大条目,bool) or not isinstance(最大条目,int) or 最大条目<=0:
        raise 文件引用本地错误('file-reference-local：maxEntries 必须是正整数')
    排除=配置['excludedDirectories'] if 'excludedDirectories' in 配置 else 默认排除目录
    for 目录基名 in 排除:
        if 目录基名=='' or '/' in 目录基名 or '\\' in 目录基名:
            raise 文件引用本地错误('file-reference-local：excludedDirectories 的每一项必须是非空的目录基名')
    return 本地文件引用配置(最大结果,最大条目,tuple(排除))

class 本地文件引用服务(文件引用服务):
    '按智能体会话 cwd 索引工作区并提供 @ 补全'

    def __init__(自身,上下文:上下文,配置:dict|None=None):
        '为每个智能体懒建索引，并在工具结果后失效'
        super().__init__(上下文)
        if 配置 is None:
            配置={}
        自身.配置=校验配置(配置)
        自身.上下文=上下文
        自身.搜索表={}
        自身.提示纤程={}
        自身.提示拆除器表=set()

        #read 工具还在时才注入 @ 路径指引
        def 安装提示(智能体:object):
            'read 工具存在时才注入文件引用指引'
            if 智能体 in 自身.提示纤程:
                return
            def 登记提示段(作用域:上下文):
                '按工具可用性决定是否展示指引'
                def 生成提示正文()->str:
                    '渲染时再看 read 是否还在'
                    return 文件引用提示 if 作用域.tools.获取('read',智能体) is not None else ''
                作用域.systemPrompt.段落({
                    'name':'context:file-reference',
                    'order':作用域.systemPrompt.获取段落顺序('FILE_REFERENCE'),
                    'text':生成提示正文,
                })
            纤程=智能体.ctx.依赖启动(['systemPrompt','tools'],登记提示段)
            自身.提示纤程[智能体]=纤程

        def 拆除提示(智能体:object):
            '失败只记日志，不阻断主流程'
            纤程=自身.提示纤程.pop(智能体,None)
            if 纤程 is None:
                return
            try:
                纤程.拆除()
            except (OSError,RuntimeError,AttributeError) as 错误:
                上下文.日志.警告('file-reference-local：提示词清理失败：'+str(错误))

        def 处理智能体创建(派发对象:作用域载体,载荷:dict,*_位置参数:object):
            '新建智能体时挂提示'
            安装提示(载荷['agent'])

        def 处理智能体拆除(派发对象:作用域载体,载荷:dict,*_位置参数:object):
            '销毁智能体时清索引与提示'
            智能体=载荷['agent']
            记录=自身.搜索表.pop(智能体,None)
            if 记录 is not None:
                记录.搜索.拆除()
            拆除提示(智能体)

        for 智能体 in 上下文.agents.列出():
            安装提示(智能体)
        上下文.监听('agent/created',处理智能体创建)
        上下文.监听('agent/disposed',处理智能体拆除)
        def 处理会话事件(派发对象:作用域载体,会话:会话,事件:会话事件):
            '文件系统变更后让索引过时'
            if 事件.类型!='tool/result':
                return
            智能体=上下文.agents.获取(会话.id)
            if 智能体 is not None:
                记录=自身.搜索表.get(智能体)
                if 记录 is not None:
                    记录.搜索.失效索引()
        上下文.监听('session/event',处理会话事件)
        def 安装搜索寿命()->可调用:
            '拆除时释放全部索引与提示纤程'
            def 拆除搜索与提示():
                '清空搜索与提示'
                for 记录 in 自身.搜索表.values():
                    记录.搜索.拆除()
                自身.搜索表.clear()
                纤程列表=list(自身.提示纤程.values())
                自身.提示纤程.clear()
                for 纤程 in 纤程列表:
                    try:
                        纤程.拆除()
                    except (OSError,RuntimeError,AttributeError):
                        pass#拆除缓存与提示纤程失败对调用方无影响；拆除器仍要继续返回
            return 拆除搜索与提示
        上下文.副作用(安装搜索寿命,'file-reference-local: search cache')

    def 列举候选(自身,智能体:object,查询:object,信号:object)->list:
        '按当前工作目录建索引；目录变了就丢掉旧索引'
        工作目录=自身.上下文.workingDirectory.确保目录(智能体)
        记录=自身.搜索表.get(智能体)
        if 记录 is None or 记录.工作目录!=工作目录:
            if 记录 is not None:
                记录.搜索.拆除()
            记录=搜索持有(工作目录,工作区文件搜索(工作目录,自身.配置))
            自身.搜索表[智能体]=记录
        return 记录.搜索.列举候选(查询,信号)

本地文件引用服务.依赖=['agents','workingDirectory']
本地文件引用服务.Config=配置模式
default=本地文件引用服务
