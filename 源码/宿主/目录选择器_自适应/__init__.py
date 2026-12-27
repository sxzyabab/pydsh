'启动时采样一次本机事实，把 native 或 browse 的后端和界面挂进加载器。页面由 pywebbridge 画'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os,sys
from ...工具.启动环境 import 取启动环境,经ssh拉起
from . import 探测,解析
from .探测 import 能否执行,有Linux选择器二进制
from .解析 import 解析目录选择后端,选择事实
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '目录选择器_自适应插件',
    '后端包','界面包',
    '能否执行','有Linux选择器二进制',
    '解析目录选择后端',
    '探测','解析',
]

后端包=frozendict({
    'native':'@deepseek-ai/dsh-host-directory-picker-native',
    'browse':'@deepseek-ai/dsh-host-directory-picker-browse',
})

界面包=frozendict({
    'native':'@deepseek-ai/dsh-client-ui-directory-picker-native',
    'browse':'@deepseek-ai/dsh-client-ui-directory-picker-browse',
})

class 目录选择器_自适应插件:
    '按启动时一次采样把后端和界面挂进同一棵加载器。失败或卸载时倒序摘掉这两条'
    依赖=['加载器']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        路径值=os.environ['PATH'] if 'PATH' in os.environ else None
        后端=解析目录选择后端(选择事实(
            sys.platform,
            经ssh拉起(取启动环境(上下文)),
            os.environ,
            有Linux选择器二进制(路径值,能否执行),
        ))

        def 挂载()->可调用:
            '先后端后界面挂进加载器。中途失败则倒序卸掉已经挂上的条目'
            加载器=上下文.加载器
            标识列表=[]

            def 卸载():
                '倒序卸掉。树已经拆掉的跳过'
                for 标识 in reversed(标识列表):
                    try:
                        条目=加载器.解析(标识)
                    except LookupError:
                        continue
                    纤程=条目.纤程
                    if 纤程 is not None:
                        纤程.拆除()
                    加载器.移除(标识)

            try:
                for 包名 in (后端包[后端],界面包[后端]):
                    标识=加载器.创建({'name':包名})
                    标识列表.append(标识)
                    条目=加载器.解析(标识)
                    纤程=条目.纤程
                    if 纤程 is None:
                        raise RuntimeError(f'目录选择未能加载 {包名}')
                    纤程.等待()
            except Exception:
                卸载()
                raise
            return 卸载

        上下文.副作用(挂载,'directory-picker-auto: interaction entries')

default=目录选择器_自适应插件
