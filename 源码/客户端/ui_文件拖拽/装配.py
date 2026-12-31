'拥有一次激活的文件传递，并把失败提示挂到壳的覆盖层'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 文件拖拽错误
lazy from . import 传递,反馈
lazy from .传递 import 文件传递
lazy from .反馈 import 文件拖拽反馈,失败变了
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面

__all__=['传递','反馈','文件拖拽界面插件']


class 文件拖拽界面插件:
    '拥有这一次激活的文件传递，并把失败提示挂到壳的覆盖层'
    依赖=['slots']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        桌面=None
        失败={'提示':None,'序号':0}#本激活唯一的失败提示状态，变化由广播告知
        def 报告失败():
            '用中文失败句换一条新提示'
            失败['序号']=失败['序号']+1
            失败['提示']={'text':'拖放失败，请重试','sequence':失败['序号']}
            上下文.广播(失败变了)
        传递器=文件传递(桌面,报告失败)
        def 接上页面(页面:页面|None):
            '挂载后接上桌面桥和这一页'
            if 页面 is None:
                raise 文件拖拽错误('调用方没有传入页面')
            传递器.页面=页面.窗口
            try:
                桥=getattr(页面.窗口,'dshDesktop',None)
                #缺属性是 undefined，不是 None。undefined 为假，再读属性会抛
                if 桥 and getattr(桥,'protocolVersion',None)==1:
                    拖拽=getattr(桥,'fileDrag',None)
                    if 拖拽:
                        传递器.桌面=拖拽
            except Exception as 错误:
                失败['序号']=失败['序号']+1
                失败['提示']={'text':str(错误),'sequence':失败['序号']}
                上下文.广播(失败变了)
        from ..ui_渲染器 import 挂载工具
        挂载工具.挂接上页面(上下文,接上页面,'ui-file-drag: 页面钩子')
        def 关掉():
            '清掉当前失败提示'
            失败['提示']=None
            上下文.广播(失败变了)
        上下文.反射.提供服务('fileDrag',{
            'actions':{'prepare':传递器.准备,'reportFailure':报告失败},
            'read':传递器.读取,
        })
        def 登记寿命()->object:
            '卸下时结束传递并清掉提示'
            def 清理():
                '结束传递，并清掉提示'
                传递器.拆除()
                关掉()
            return 清理
        上下文.副作用(登记寿命)
        def 注入(*位置参数:object)->dict:
            '覆盖层只拿失败提示的存储与关掉动作'
            return {
                '失败提示':失败,
                'dismiss':关掉,
            }
        def 挂反馈()->object:
            '登记失败提示'
            return 上下文.slots.register({
                'name':'shell.overlay',
                'id':'file-drag.feedback',
                'inject':注入,
            },文件拖拽反馈)
        上下文.slots.inject('shell.overlay',挂反馈)

default=文件拖拽界面插件
