'把条目表装进一棵树：先全部启动，再统一审计'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import sys
lazy from traceback import format_exception as 格式化异常栈
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['条目装配工具']


class 条目装配工具:
    '把条目表装进一棵树'

    @staticmethod
    def 装上条目(上下文:上下文,条目表:list,标题:str,必需标识:object=None,收集:可调用|None=None):
        '按序启动全部插件，再汇总失败。树上没有的依赖，或必需条目失败，都拒绝这次启动。'
        from ...依赖.cordis import 纤程状态
        #逐条加载由 cordis 日志频道记录；先全部启动，依赖齐了自己会加载
        结果=[]
        for 标识,入口,配置 in 条目表:
            结果.append((标识,上下文.启动插件(入口,{} if 配置 is None else 配置)))
        #收集器收下标题和 (标识, 纤程) 表，调用方可留底
        if 收集 is not None:
            收集(标题,结果)
        #插件体或配置失败、依赖没齐、可选降级、必需失败分四类
        失败=[]
        挂起=[]
        可选降级=[]
        必需失败=[]
        for 标识,纤程 in 结果:
            try:
                纤程.等待()#取出启动错误
            except Exception as 错误:
                栈=格式化异常栈(type(错误),错误,错误.__traceback__)
                失败.append(标识+'：'+''.join(栈).rstrip('\n'))
                if 必需标识 is not None and 标识 in 必需标识:
                    必需失败.append(标识)
                continue
            可选缺失=纤程.可选依赖缺失#缺了不阻塞，只报告
            if 可选缺失:
                可选降级.append(标识+'：缺少可选服务 '+', '.join(可选缺失))
            if 纤程.状态!=纤程状态.已激活:
                缺失=sorted(名 for 名 in 纤程.依赖表 if 上下文.get(名) is None)
                挂起.append(标识+'：缺少服务 '+', '.join(缺失))
                if 必需标识 is not None and 标识 in 必需标识:
                    必需失败.append(标识)
        #必需失败或树上没有的服务就拒绝；其它失败只打印后继续
        if 失败 or 挂起:
            行=[标题+'未能全部激活，下列功能不可用']
            if 失败:
                行.append('失败 '+str(len(失败))+' 条：')
                for 项 in 失败:
                    行.extend('  '+一行 for 一行 in 项.split('\n'))
            if 挂起:
                行.append('挂起 '+str(len(挂起))+' 条：')
                行.extend('  '+项 for 项 in 挂起)
            #依赖此刻没人提供，等它的条目永远不会激活
            缺服务={}
            for 标识,纤程 in 结果:
                if 纤程.状态==纤程状态.已激活:
                    continue
                for 服务名 in 纤程.依赖表:
                    if 上下文.get(服务名) is None:
                        缺服务.setdefault(服务名,[]).append(标识)
            if 缺服务:
                行.append('树上不存在的服务 '+str(len(缺服务))+' 个：')
                for 服务名 in sorted(缺服务):
                    行.append('  '+服务名+' ← '+', '.join(缺服务[服务名]))
                行.append('  等这些服务的条目永远不会激活，所以这次启动失败；补上提供方或把这些条目从表里摘掉')
            文本='\n'.join(行)
            if len(必需失败)>0 or len(缺服务)>0:
                raise RuntimeError(文本+'（必需条目失败：'+', '.join(sorted(必需失败))+'）')
            print(文本,file=sys.stderr)
            print('（以上条目不是必需项，启动继续；但上面列出的功能不可用）',file=sys.stderr)
        if 可选降级:
            print(标题+'里有条目在缺可选服务的状态下启动，相关功能可能降级：',file=sys.stderr)
            for 项 in 可选降级:
                print('  '+项,file=sys.stderr)
