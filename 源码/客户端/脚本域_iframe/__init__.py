'可选的 iframe 脚本环境提供方。有页面文档时登记；没有页面则空转'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .iframe import iframe脚本域,iframe元素,脚本域错误
lazy from . import 异常

if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['脚本域iframe插件']


class 脚本域iframe插件:
    '有页面文档时登记；没有页面就只在宿主侧空转'
    依赖=['scriptRealms']#脚本域注册表由内核的 scriptRealms 插件提供

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        页面文档=配置值['document'] if 配置值 is not None and 'document' in 配置值 else None
        if 页面文档 is None:
            return#没有页面，无法建 iframe
        def 创建(创建选项:dict)->iframe脚本域:
            '建一个隐藏同源 iframe，并返回它的脚本域'
            帧=None
            try:
                帧名=f"realm-iframe-{创建选项['id']}"
                帧=iframe元素({
                    'hidden':True,'tabIndex':-1,'aria-hidden':'true',
                    'name':帧名,'title':帧名,'data-realm':创建选项['id'],
                })
                页面文档.body.追加子节点(帧)
                窗口=帧.contentWindow
                文档=帧.contentDocument
                if 窗口 is None or 文档 is None:
                    raise 脚本域错误('create',创建选项['id'],'初始 iframe 文档不可用')
                文档.title=帧名
                return iframe脚本域(帧,窗口,文档,页面文档,创建选项)
            except 脚本域错误:
                if 帧 is not None:
                    帧.remove()
                raise
            except BaseException as 原因:
                if 帧 is not None:
                    帧.remove()
                raise 脚本域错误(
                    'create',创建选项['id'],f'无法创建 iframe {创建选项["id"]!r}',原因=原因,
                ) from 原因
        上下文.scriptRealms.登记('iframe',{'create':创建})

default=脚本域iframe插件
