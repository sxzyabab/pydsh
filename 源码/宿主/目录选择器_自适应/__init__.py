'启动时采样一次本机事实，把 native 或 browse 的后端和界面挂进加载器。页面由 pywebbridge 画'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,sys
lazy from ...工具.启动环境 import 启动环境工具
lazy from . import 探测,解析
lazy from .探测 import Linux选择器二进制
lazy from .解析 import 选择事实,环境工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '目录选择器_自适应插件',
    '后端包','界面包',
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
        if 路径值 is None:#对应 ?? ''
            路径文本=''
        else:
            路径文本=路径值
        有选择器=False
        for 目录 in 路径文本.split(os.pathsep):
            if 目录=='':
                continue
            #每个目录先试 zenity，再试 kdialog
            for 二进制名 in Linux选择器二进制:
                候选=os.path.join(目录,二进制名)
                try:#对应 accessSync(候选, X_OK)
                    可执行=os.access(候选,os.X_OK)
                except OSError as 权限错误:
                    可执行=False
                if 可执行:
                    有选择器=True
                    break
            if 有选择器:
                break
        事实=选择事实(
            sys.platform,
            启动环境工具.经ssh拉起(启动环境工具.取启动环境(上下文)),
            os.environ,
            有选择器,
        )
        if 事实.经ssh:
            后端='browse'
        else:
            平台=事实.平台
            if 平台=='darwin' or 平台=='win32':
                后端='native'
            elif 平台!='linux' or not 事实.有Linux选择器:
                后端='browse'
            else:
                环境=事实.环境
                显示=环境['DISPLAY'] if 'DISPLAY' in 环境 else None
                wayland=环境['WAYLAND_DISPLAY'] if 'WAYLAND_DISPLAY' in 环境 else None
                if 环境工具.环境有值(显示) or 环境工具.环境有值(wayland):
                    后端='native'
                else:
                    后端='browse'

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
