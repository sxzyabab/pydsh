'一个组合包的页：开关、卸载、行和来源'
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import code,div,p,span
from ..ui_基础界面组件 import 图标垃圾桶16,图标刷新16
from ..ui_基础界面组件 import 按钮
from ..ui_基础界面组件 import 开关标记
from ..ui_基础界面组件 import 组件
from .常量 import 预览文件,样式模块
from .构件 import 预览地址
from .骨架 import 题行,包状态标签列
from .呈现 import 错误说明,可更新,包展示信息,包状态
from .画稿与预览 import 包画稿,包预览,元数据错误
from .来源与行区 import 新建来源区,行区
from .详情 import 详情顶,包引用,详情动作区,详情主区,详情区,详情配置区,详情说明,详情标题

__all__=['包详情']


@数据类(frozen=True)
class 包详情规格:
    '一个组合包页这一轮要画的东西。渲染只读这里'
    组合包:dict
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


def 读包详情规格(属性):
    '只收包、解析、渲染槽和若干回调。包、解析或渲染槽缺了就抛'
    if type(属性) is not dict:
        raise TypeError('包详情份额必须是 dict')
    for 键 in ('pkg','resolveText','renderSlot'):
        if 键 not in 属性:
            raise ValueError('包详情份额缺少 '+键)
    return 包详情规格(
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
    def __init__(自身,属性):
        '规格与失败过的画稿留在实例上'
        super().__init__(属性)
        自身.规格=读包详情规格(自身.属性)
        自身.画稿失败={}
        自身.预览失败={}

    def 子组件(自身):
        '行区是独立子树，筛选词和失败过的行留它身上'
        自身.规格=读包详情规格(自身.属性)
        包=自身.规格.组合包
        if 包.get('availability')=='missing':
            return ()
        return (('行区',行区,{
            'rows':包['rows'],
            'resolveText':自身.规格.解析文本,
            'toggle':自身.规格.行切换,
            'configure':自身.规格.行配置,
        }),)

    def 渲染(自身):
        '画出详情。来源、配置与行区依次进描述'
        # 更新、卸载和启用开关放进动作区
        规格=自身.规格
        包=规格.组合包
        文=包展示信息(包,规格.解析文本)
        状态=包状态(包)
        主体={'kind':'bundle','pkg':包引用(包)}
        动作子=[规格.渲染槽('plugins.detail.actions',{'subject':主体})]
        if 可更新(包):
            动作子.append(按钮(
                '更新',
                变体='outline',尺寸='sm',
                图标=图标刷新16({'size':13}),
                禁用=规格.是否忙碌,
                无障碍名=f"更新 {文['title']}",
                按下=自身.点击_更新按钮,
            ))
        if 包.get('installed') is True or 包.get('removable') is True:
            动作子.append(按钮(
                '卸载',
                变体='outline',尺寸='sm',附加类='danger',
                图标=图标垃圾桶16({'size':13}),
                无障碍名=f"卸载 {文['title']}",
                禁用=规格.是否忙碌 or 包.get('removable') is not True or 包.get('readOnlyReason') is not None,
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
                'src':None if 包.get('meta') is None else 包['meta'].get('icon'),
                '失败源':自身.取失败(自身.画稿失败,'图标'),
                '记失败':自身.记图标失败,
            }),
            'actions':动作,
        })
        题子=[详情标题(文['title'])]
        if 包.get('version') is not None:
            题子.append(span({
                'class':'tag versionTag',
                'data-tone':'neutral',
                'data-dsh-css':样式模块,
            },f"v{包['version']}"))
        题子.extend(包状态标签列(包,文,状态))
        题子.append(规格.渲染槽('plugins.detail.badge',{'subject':主体}))
        主子=[
            题行(*题子),
            p({'class':'detailName','data-dsh-css':样式模块},code({'data-plugin-name':''},包['name'])),
        ]
        if 文['description'] is not None:
            主子.append(详情说明(文['description']))
        # 元信息错误、运行原因和功能预览
        子=[顶,详情主区(*主子)]
        错=None if 包.get('meta') is None else 包['meta'].get('error')
        if 错 is not None:
            子.append(元数据错误(错))
        if 包.get('error') is not None:
            子.append(p({'data-dsh-css':样式模块,'class':'reason','role':'status'},
                '原因'+'：'+错误说明(包['error'])))
        if 包.get('readOnlyReason') is not None:
            子.append(p({'data-dsh-css':样式模块,'class':'reason','role':'status'},
                错误说明({'code':包['readOnlyReason']})))
        if 包['name'] in 预览文件:
            子.append(包预览({
                'src':预览地址(预览文件[包['name']]),
                'title':文['title'],
                '失败源':自身.取失败(自身.预览失败,'预览'),
                '记失败':自身.记预览失败,
            }))
        # 配置、行区和来源
        区子=[]
        if 规格.已配置:
            区子.append(详情配置区(
                规格.渲染槽('plugins.bundle.config',{'view':'page'},{'entryKey':包['name']}),
            ))
        if 包.get('availability')!='missing':
            区子.append(自身.取坑('行区'))
        来源=新建来源区(包)
        if 来源 is not None:
            区子.append(来源)
        区子.append(规格.渲染槽('plugins.detail.section',{'subject':主体}))
        子.append(详情区(*区子))
        return div({
            'class':'detail',
            'data-dsh-css':样式模块,
            'data-plugin-detail':包['name'],
        },*子)

    def 取失败(自身,地址表,地址键):
        '这张表里记过就交回失败地址，否则没有'
        return 地址表.get(地址键)

    def 新建启用开关(自身,包,展示):
        '组合包的启用开关。Host 拒绝或读不了时锁上，并说明原因'
        锁=包.get('readOnlyReason') is not None
        读不了=包.get('enabled') is not True and 包.get('error') is not None
        可装缺文件=包.get('availability')=='missing' and 包.get('installTarget') is not None
        题文=None
        if 锁:
            题文=错误说明({'code':包['readOnlyReason']})
        return 开关标记(
            选中=包.get('enabled') is True,
            禁用=自身.规格.是否忙碌 or 锁 or (读不了 and not 可装缺文件),
            标签=f"启用 {展示['title'] or ''}",
            题文=题文,
            变更=自身.点击_启用开关,
        )

    def 记图标失败(自身,地址):
        '组合包的图标解码失败，记下来让下一轮画默认稿'
        自身.画稿失败['图标']=地址
        自身.刷新()

    def 记预览失败(自身,地址):
        '功能预览解码失败，记下来让下一轮换成一句说明'
        自身.预览失败['预览']=地址
        自身.刷新()

    def 点击_更新按钮(自身,_事件=None):
        '把更新交给当前份额'
        if 自身.规格.更新包 is not None:
            自身.规格.更新包()

    def 点击_卸载按钮(自身,_事件=None):
        '把卸载交给当前份额'
        if 自身.规格.卸载包 is not None:
            自身.规格.卸载包()

    def 点击_启用开关(自身,启用):
        '把启停交给当前份额'
        if 自身.规格.设启用 is not None:
            自身.规格.设启用(启用)
