'快捷键速查插件。命令和入口共用一份已声明的存储'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 快捷键界面错误
lazy from ..ui_基础界面组件 import 模态层
lazy from . import 反馈
lazy from . import 图标
lazy from . import 编辑器
lazy from . import 快捷键规格
lazy from . import 速查对话框
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['反馈','图标','编辑器','快捷键规格','速查对话框','快捷键界面插件']

快捷键状态变了='shortcuts/changed'#快捷键注册表重算完广播
速查面板变了='shortcuts/panel-changed'#速查存储换值后广播

@数据类
class 速查状态:
    '快捷键速查的一份快照。关着、空查询、焦点代数 0'
    打开:bool=False
    查询:str=''
    焦点请求:int=0


class 速查存储:
    '设置行和浮层共用的可见性'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=速查状态()

    def 读快照(自身)->速查状态:
        '当前速查快照。两次变化之间是同一个对象'
        return 自身.状态

    def 订(自身,监听:可调用)->可调用:
        '速查开关、查询与焦点请求变了就通知。广播不带载荷，这里折成无参回调'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听(速查面板变了,变化)

    def 打开(自身):
        '打开，并把焦点代数加一'
        自身.状态.打开=True
        自身.状态.焦点请求=自身.状态.焦点请求+1
        自身.上下文.广播(速查面板变了)

    def 关闭(自身):
        '关掉，并清空查询'
        自身.状态.打开=False
        自身.状态.查询=''
        自身.上下文.广播(速查面板变了)

    def 搜索(自身,查询:str):
        '写入查询'
        自身.状态.查询=查询
        自身.上下文.广播(速查面板变了)


class 快捷键界面插件:
    '登记速查命令、设置行，以及唯一的壳层浮层'
    依赖=['shortcuts','slots']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        句柄=速查存储(上下文)
        def 编辑(*位置参数:object)->dict:
            '转发 shortcuts.edit'
            return 上下文.shortcuts.edit(*位置参数)
        def 录键(开:object)->object:
            '转发 shortcuts.recording'
            return 上下文.shortcuts.recording(开)
        def 描述绑定(绑定:object)->dict:
            '转发 shortcuts.describeBinding'
            return 上下文.shortcuts.describeBinding(绑定)
        固定表=[
            {
                'id':'move',
                'keys':['↑','↓'],
                'bindings':[
                    {'code':'ArrowUp','modifiers':[]},
                    {'code':'ArrowDown','modifiers':[]},
                ],
                'group':'menus',
                'label':'移动菜单选择',
            },
            {
                'id':'select',
                'keys':['Enter'],
                'bindings':[{'code':'Enter','modifiers':[]}],
                'group':'menus',
                'label':'选择菜单项',
            },
            {
                'id':'dismiss',
                'keys':['Esc'],
                'bindings':[{'code':'Escape','modifiers':[]}],
                'group':'menus',
                'label':'关闭菜单或顶层弹窗',
            },
        ]
        for 行 in 固定表:
            def 标签(文:str=行['label'])->str:
                '固定动作的展示名'
                return 文
            命令={
                'id':'fixed.'+行['id'],
                'keys':行['keys'],
                'bindings':行['bindings'],
                'group':行['group'],
                'label':标签,
            }
            def 登记固定(项:dict=命令)->object:
                '登记一条固定命令'
                return 上下文.shortcuts.registerFixed(项)
            上下文.副作用(登记固定,'shortcuts: '+命令['id'])
        def 注入面(*位置参数:object)->dict:
            '平台、运行时、快捷键服务与速查存储。读与订阅都归对象自己'
            return {
                'platform':上下文.shortcuts.platform,
                'runtime':上下文.shortcuts.runtime,
                'edit':编辑,
                'recording':录键,
                'describeBinding':描述绑定,
                '快捷键':上下文.shortcuts,
                '存储':句柄,
            }
        def 挂设置行()->object:
            '通用设置里的快捷键行'
            return 上下文.slots.register({
                'name':'settings.general.item',
                'id':'shortcuts',
                'order':16,
                'inject':注入面,
            },快捷键规格.快捷键设置行)
        上下文.slots.inject('settings.general.item',挂设置行)
        def 挂浮层()->可调用:
            '登记打开速查的命令，以及壳层浮层'
            def 解析(面:dict)->dict:
                '被别的模态挡住就放过。开着就关，否则打开'
                模态=面['modal']
                if 模态 is not None and 模态!='settings' and 模态!='shortcuts':
                    return {'status':'blocked','reason':'modal'}
                def 跑():
                    '开着速查就关最前的模态，否则打开'
                    if 模态=='shortcuts':
                        目标=面.get('target') if isinstance(面,dict) else None
                        if 目标 is None:
                            raise 快捷键界面错误('调用方没有传入页面')
                        模态层.关栈顶模态(目标.ownerDocument)
                    else:
                        句柄.打开()
                return {'status':'handled','run':跑}
            def 命令名()->str:
                '命令面板上的名字'
                return '快捷键速查'
            卸命令=上下文.shortcuts.register({
                'id':'shortcuts.open',
                'label':命令名,
                'aliases':['shortcuts','keyboard shortcuts'],
                'defaults':{
                    'desktop:macos':{'code':'Slash','modifiers':['primary']},
                    'desktop:windows':{'code':'Slash','modifiers':['primary']},
                    'desktop:linux':{'code':'Slash','modifiers':['primary']},
                    'web:macos':{'code':'Slash','modifiers':['primary']},
                    'web:windows':{'code':'Slash','modifiers':['primary']},
                    'web:linux':{'code':'Slash','modifiers':['primary']},
                },
                'regions':['page','editable','terminal'],
                'modals':['settings','shortcuts'],
                'resolve':解析,
            })
            卸槽=上下文.slots.register({
                'name':'shell.overlay',
                'id':'shortcuts',
                'inject':注入面,
            },速查对话框.快捷键速查)
            def 拆():
                '卸掉命令和浮层'
                卸命令()
                卸槽()
            return 拆
        上下文.slots.inject('shell.overlay',挂浮层)

default=快捷键界面插件
