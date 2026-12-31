'添加插件的按钮组，以及卸载确认'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span,元素
lazy from ..ui_基础界面组件 import 描边图标集,具名图标
lazy from ..ui_基础界面组件 import 模态规格,模态样式模块
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 组件
lazy from .常量 import 样式模块

__all__=['添加插件菜单','确认对话框','添加菜单规格','确认规格']


@数据类(frozen=True)
class 添加菜单规格:
    '添加按钮组这一轮要画的东西。渲染只读这里'
    渲染槽:可调用
    禁用:bool=False
    打开安装:object=None

    @classmethod
    def 从份额(类,属性:dict)->添加菜单规格:
        '只收渲染槽、禁用和打开安装。渲染槽缺了就抛，禁用缺席为假'
        if type(属性) is not dict:
            raise TypeError('添加插件菜单份额必须是 dict')
        if 'renderSlot' not in 属性:
            raise ValueError('添加插件菜单份额缺少 renderSlot')
        return 类(
            渲染槽=属性['renderSlot'],
            禁用=属性.get('disabled') is True,
            打开安装=属性.get('openInstall'),
        )


class 添加插件菜单(组件):
    '主按钮安装，旁边的菜单列出其余添加方式'

    def __init__(自身,属性:dict):
        '开合是本地状态，规格每轮重读'
        super().__init__(属性)
        自身.规格=添加菜单规格.从份额(自身.属性)
        自身.开=False

    def 渲染(自身)->元素:
        '一组按钮。键盘在组内时方向键与 Escape 都归这里'
        自身.规格=添加菜单规格.从份额(自身.属性)
        规格=自身.规格
        # 装上安装钮和打开菜单的箭头
        子=[
            按钮(
                '添加插件',
                变体='primary',尺寸='sm',附加类='addPrimary',
                图标=具名图标.加号16({'size':13}),
                禁用=规格.禁用,
                按下=自身.主安装,
            ),
            按钮(
                图标=描边图标集.下箭头({'size':12}),
                变体='primary',尺寸='sm',附加类='addMore',
                禁用=规格.禁用,
                无障碍名='选择添加插件方式',
                按下=自身.点击_更多按钮,
                额外属性={
                    'aria-haspopup':'menu',
                    'aria-expanded':'true' if 自身.开 else 'false',
                },
            ),
        ]
        # 菜单开着就附上这一轮的贡献行
        if 自身.开:
            子.append(自身.计算菜单(规格))
        return div({
            'class':'addGroup',
            'data-dsh-css':样式模块,
            'role':'group',
            'aria-label':'添加插件',
            '键按下时':自身.按键,
        },*子)

    def 计算菜单(自身,规格:添加菜单规格)->元素:
        '菜单表面。插件贡献的行紧跟安装项'
        项子=[
            具名图标.下载16({'size':14}),
            span({'class':'addMenuItem','data-dsh-css':样式模块},
                span({},'安装第三方插件'),
                span({'class':'addMenuDescription','data-dsh-css':样式模块},
                    '支持 npm 包、Git 仓库和本地目录'),
            ),
        ]
        return div({'class':'addMenu','data-dsh-css':样式模块,'role':'menu'},
            button({
                'type':'button',
                'role':'menuitem',
                'class':'菜单项',
                '被点击时':自身.选现成,
            },*项子),
            规格.渲染槽('plugins.add.actions',{'onDismiss':自身.关掉}),
        )

    def 按键(自身,事件:object):
        '关闭时按下方向键打开，打开时 Escape 收起'
        if 事件.key=='Escape' and 自身.开 is True:
            自身.关掉()
            return
        if 事件.key=='ArrowDown' and 自身.开 is not True:
            事件.preventDefault()
            自身.开=True
            自身.刷新()

    def 主安装(自身,_事件:object=None):
        '关掉菜单并打开安装'
        自身.开=False
        自身.刷新()
        if 自身.规格.打开安装 is not None:
            自身.规格.打开安装()

    def 点击_更多按钮(自身,_事件:object=None):
        '翻转菜单'
        自身.开=自身.开 is not True
        自身.刷新()

    def 选现成(自身,_事件:object=None):
        '关掉菜单并打开安装'
        自身.开=False
        自身.刷新()
        if 自身.规格.打开安装 is not None:
            自身.规格.打开安装()

    def 关掉(自身,事件:object=None):
        '收起菜单并重画这一组'
        自身.开=False
        自身.刷新()


@数据类(frozen=True)
class 确认规格:
    '卸载确认这一轮要画的东西。渲染只读这里'
    插件名称:str
    确认卸载:可调用
    取消:可调用

    @classmethod
    def 从份额(类,属性:dict)->确认规格:
        '只收名称、确认和取消。确认或取消缺了就抛，名称缺席为空串'
        if type(属性) is not dict:
            raise TypeError('确认对话框份额必须是 dict')
        for 键 in ('onConfirm','onCancel'):
            if 键 not in 属性:
                raise ValueError('确认对话框份额缺少 '+键)
        名=属性.get('name')
        return 类(
            插件名称='' if 名 is None else str(名),
            确认卸载=属性['onConfirm'],
            取消=属性['onCancel'],
        )


class 确认对话框(组件):
    '卸载前的确认。整棵模态由这一轮份额算出'

    def 渲染(自身)->元素:
        '遮罩与对话框。取消和卸载两颗按钮交给模态排'
        规格=确认规格.从份额(自身.属性)
        框规格=模态规格.从份额({
            'open':True,
            'title':f"卸载「{规格.插件名称}」？",
            'closeLabel':'关闭',
            'description':'卸载后它提供的功能会消失。',
            'onClose':规格.取消,
            'footer':[
                按钮('取消',变体='outline',按下=规格.取消),
                按钮(
                    '卸载',变体='primary',附加类='dangerButton',
                    额外属性={'data-dsh-css':样式模块},
                    按下=规格.确认卸载,
                ),
            ],
        })
        return div({'class':'root','data-dsh-css':模态样式模块},
            *框规格.拼对话框(自身.点击_关闭按钮))

    def 点击_关闭按钮(自身,_事件:object=None):
        '关闭钮走取消'
        确认规格.从份额(自身.属性).取消()
