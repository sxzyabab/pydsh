'一张签的读面。状态在右侧侧栏存储上，读发生在提交里'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...ui_停靠套件 import 查找标签窗格
lazy from ...ui_通用设置 import 快捷键变了
lazy from ..异常 import 右侧侧栏错误
lazy from ..状态.存储 import 页签变了

__all__=['页签信息','页签变了','快捷键变了']


class 页签信息:
    '一张签的只读面。取签上下文 每轮交出面板规格、签号、是否标题与出现次'
    def __init__(自身,取签上下文:可调用):
        '记下取上下文的那一份闭包'
        自身.取签上下文=取签上下文

    def 读(自身)->dict:
        '侧栏呈现、所在窗和这张签'
        上下文=自身.取签上下文()
        面板=上下文['面板']
        签号=上下文['签号']
        表面=面板.存储.读快照().按会话.get(面板.会话标识)
        布局=None if 表面 is None else 表面.布局
        导航=面板.标签域.出现(面板.会话标识,{'id':签号})['navigation'].读快照()
        签=None if 布局 is None else 布局['tabs'].get(签号)
        if 布局 is None or 签 is None or 导航 is None:
            raise 右侧侧栏错误('右侧侧栏：会话 "'+str(面板.会话标识)+'" 里标签 "'+str(签号)+'" 尚未提交')
        窗=查找标签窗格(布局,签号)
        可见=面板.活动 and (窗['host']=='float' or (布局['expanded'] and (上下文['是标题'] or 窗.get('activeTabId')==签号)))
        刷新键=None
        for 行 in 面板.快捷键.读目录():
            if 行.get('id')=='page.refresh':
                刷新键=行
                break
        结果=dict(签)
        结果['visible']=可见
        结果['navigation']=导航
        结果['出现标识']=上下文['出现']['id']
        结果['actions']=上下文['出现']['tabActions']
        结果['refreshShortcut']=刷新键
        return {
            'sidebar':{'expanded':布局['expanded'],'fullscreen':面板.全屏},
            'panel':{'id':窗['id']},
            'tab':结果,
        }
