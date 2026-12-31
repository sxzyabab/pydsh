'一个组合包的页：开关、卸载、行和来源'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import code,div,p,span,元素
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 开关标记
lazy from ..ui_基础界面组件 import 组件
lazy from .常量 import 预览文件,样式模块
lazy from .构件 import 预览资产
lazy from .骨架 import 标题行,状态标签工具
lazy from .画稿与预览 import 包画稿,包预览,元数据错误
lazy from .来源与行区 import 来源区工具,行区
lazy from .详情 import 详情顶,详情动作区,详情主区,详情区,详情配置区,详情说明,详情标题
if 仅类型检查:
    from .呈现 import 包展示
    from .装载存储 import 组合包快照

__all__=['包详情','包详情规格']


@数据类(frozen=True)
class 包详情规格:
    '一个组合包页这一轮要画的东西。渲染只读这里'
    组合包:object
    解析文本:可调用
    渲染槽:可调用
    是否忙碌:bool=False
    来自更多:bool=False
    已配置:bool=False
    行切换:object=None
    行配置:object=None
    返回上一层:object=None
    设启用:object=None
    卸载包:object=None
    更新包:object=None

    @classmethod
    def 从份额(类,属性:dict)->包详情规格:
        '只收包、解析、渲染槽和若干回调。包、解析或渲染槽缺了就抛'
        if type(属性) is not dict:
            raise TypeError('包详情份额必须是 dict')
        for 键 in ('pkg','resolveText','renderSlot'):
            if 键 not in 属性:
                raise ValueError('包详情份额缺少 '+键)
        return 类(
            组合包=属性['pkg'],
            解析文本=属性['resolveText'],
            渲染槽=属性['renderSlot'],
            是否忙碌=属性.get('busy') is True,
            来自更多=属性.get('inMore') is True,
            已配置=属性.get('configured') is True,
            行切换=属性.get('toggle'),
            行配置=属性.get('configure'),
            返回上一层=属性.get('onBack'),
            设启用=属性.get('onSetEnabled'),
            卸载包=属性.get('onUninstall'),
            更新包=属性.get('onUpdate'),
        )


class 包详情(组件):
    '一个组合包的页：开关、卸载、行和来源'

    def __init__(自身,属性:dict):
        '规格与失败过的画稿留在实例上'
        super().__init__(属性)
        自身.规格=包详情规格.从份额(自身.属性)
        自身.画稿失败={}
        自身.预览失败={}

    def 子组件(自身)->tuple:
        '行区是独立子树，筛选词和失败过的行留它身上'
        自身.规格=包详情规格.从份额(自身.属性)
        包=自身.规格.组合包
        if 包.可得性=='missing':
            return ()
        return (('行区',行区,{
            'rows':包.行表,
            'resolveText':自身.规格.解析文本,
            'toggle':自身.规格.行切换,
            'configure':自身.规格.行配置,
        }),)

    def 渲染(自身)->元素:
        '画出详情。来源、配置与行区依次进描述'
        规格=自身.规格
        包=规格.组合包
        文=包.展示(规格.解析文本)
        主体={'kind':'bundle','pkg':包.成引用()}
        动作子=[规格.渲染槽('plugins.detail.actions',{'subject':主体})]
        # 更新、卸载和启用开关放进动作区
        if 包.可更新():
            动作子.append(按钮(
                '更新',
                变体='outline',尺寸='sm',
                图标=具名图标.刷新16({'size':13}),
                禁用=规格.是否忙碌,
                无障碍名=f"更新 {文.标题}",
                按下=自身.点击_更新按钮,
            ))
        if 包.已装 is True or 包.可移除 is True:
            动作子.append(按钮(
                '卸载',
                变体='outline',尺寸='sm',附加类='danger',
                图标=具名图标.垃圾桶16({'size':13}),
                无障碍名=f"卸载 {文.标题}",
                禁用=规格.是否忙碌 or 包.可移除 is not True or 包.只读理由 is not None,
                按下=自身.点击_卸载按钮,
            ))
        动作子.append(自身.新建启用开关(包,文))
        动作=详情动作区(*动作子)
        # 顶栏屑和标题，版本与状态标签跟在后面
        if 规格.来自更多:
            屑标签='返回 实验性插件'
            屑正文='实验性插件'
        else:
            屑标签='返回插件'
            屑正文='插件'
        顶=详情顶({
            'crumbLabel':屑标签,
            'crumbText':屑正文,
            'onBack':规格.返回上一层,
            'icon':包画稿({
                'src':包.图标(),
                '失败源':自身.画稿失败.get('图标'),
                '记失败':自身.记图标失败,
            }),
            'actions':动作,
        })
        题子=[详情标题(文.标题)]
        if 包.版本 is not None:
            题子.append(span({
                'class':'tag versionTag',
                'data-tone':'neutral',
                'data-dsh-css':样式模块,
            },f"v{包.版本}"))
        题子.extend(状态标签工具.包列(包,文))
        题子.append(规格.渲染槽('plugins.detail.badge',{'subject':主体}))
        主子=[
            标题行(*题子),
            p({'class':'detailName','data-dsh-css':样式模块},code({'data-plugin-name':''},包.名称)),
        ]
        if 文.说明 is not None:
            主子.append(详情说明(文.说明))
        # 元信息错误、运行原因和功能预览
        子=[顶,详情主区(*主子)]
        错=包.元信息错误()
        if 错 is not None:
            子.append(元数据错误(错))
        if 包.错误 is not None:
            子.append(p({'data-dsh-css':样式模块,'class':'reason','role':'status'},
                '原因'+'：'+包.错误.说明()))
        锁句=包.锁住理由()
        if 锁句 is not None:
            子.append(p({'data-dsh-css':样式模块,'class':'reason','role':'status'},锁句))
        if 包.名称 in 预览文件:
            子.append(包预览({
                'src':预览资产.地址(预览文件[包.名称]),
                'title':文.标题,
                '失败源':自身.预览失败.get('预览'),
                '记失败':自身.记预览失败,
            }))
        # 配置、行区和来源
        区子=[]
        if 规格.已配置:
            区子.append(详情配置区(
                规格.渲染槽('plugins.bundle.config',{'view':'page'},{'entryKey':包.名称}),
            ))
        if 包.可得性!='missing':
            区子.append(自身.取坑('行区'))
        来源=来源区工具.造(包)
        if 来源 is not None:
            区子.append(来源)
        区子.append(规格.渲染槽('plugins.detail.section',{'subject':主体}))
        子.append(详情区(*区子))
        return div({
            'class':'detail',
            'data-dsh-css':样式模块,
            'data-plugin-detail':包.名称,
        },*子)

    def 新建启用开关(自身,包:组合包快照,展示:包展示)->元素:
        '组合包的启用开关。Host 拒绝或读不了时锁上，并说明原因'
        锁句=包.锁住理由()
        return 开关标记(
            选中=包.启用,
            禁用=自身.规格.是否忙碌 or 锁句 is not None or (包.读不出状态() and not 包.缺文件可装()),
            标签=f"启用 {展示.标题 or ''}",
            题文=锁句,
            变更=自身.点击_启用开关,
        )

    def 记图标失败(自身,地址:str|None):
        '组合包的图标解码失败，记下来让下一轮画默认稿'
        自身.画稿失败['图标']=地址
        自身.刷新()

    def 记预览失败(自身,地址:str|None):
        '功能预览解码失败，记下来让下一轮换成一句说明'
        自身.预览失败['预览']=地址
        自身.刷新()

    def 点击_更新按钮(自身,_事件:object=None):
        '把更新交给当前份额'
        if 自身.规格.更新包 is not None:
            自身.规格.更新包()

    def 点击_卸载按钮(自身,_事件:object=None):
        '把卸载交给当前份额'
        if 自身.规格.卸载包 is not None:
            自身.规格.卸载包()

    def 点击_启用开关(自身,启用:bool):
        '把启停交给当前份额'
        if 自身.规格.设启用 is not None:
            自身.规格.设启用(启用)
