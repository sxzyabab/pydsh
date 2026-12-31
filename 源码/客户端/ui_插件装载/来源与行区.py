'组合包的来源信息与组件行区'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,code,dd,div,dl,dt,h4,input,li,p,section,span,ul,元素
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 开关标记
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import 组件
lazy from .常量 import 行筛选阈值,样式模块
lazy from .呈现 import 管理错误
lazy from .画稿与预览 import 包画稿,元数据错误
lazy from .详情 import 详情分区
if 仅类型检查:
    from .呈现 import 行展示
    from .装载存储 import 组合包快照,行快照

__all__=['来源区工具','行区','行区状态句']


class 行区状态句(p):
    '组件行区里的一句空态说明'
    def __init__(自身,文本:str):
        super().__init__({'data-dsh-css':样式模块,'class':'status'},文本)


class 来源区工具:
    '声明的安装来源和版本'

    @staticmethod
    def 造(包:组合包快照)->元素|None:
        '内置且没有来源、未安装、也不是可选包时不画'
        if 包.来源 is None and 包.已装 is not True and 包.可得性=='installation' and 包.可选 is not True:
            return None
        行=[]
        if 包.来源 is not None:
            行.append(div({},dt({},'代码来源'),dd({},code({},包.来源))))
        elif 包.可得性=='missing':
            行.append(div({},dt({},'代码来源'),dd({},'包不可用' if 包.已装 is True else '未安装')))
        else:
            行.append(div({},dt({},'代码来源'),dd({},'内置')))
        if 包.版本 is not None:
            行.append(div({},dt({},'当前版本'),dd({},包.版本)))
        目标=包.安装目标
        if 目标 is not None:
            行.append(div({},dt({},'当前 DSH 对应来源'),dd({},code({},目标.规格))))
            行.append(div({},dt({},'当前 DSH 对应版本'),dd({},目标.版本)))
        return 详情分区(
            h4({'class':'sectionTitle','data-dsh-css':样式模块},'来源信息'),
            dl({'class':'facts','data-dsh-css':样式模块},*行),
            额外={'data-plugin-source':''},
        )


@数据类(frozen=True)
class 行区规格:
    '行区这一轮要画的东西。渲染只读这里'
    行表:tuple
    解析文本:可调用
    切换:object
    配置:object

    @classmethod
    def 从份额(类,属性:dict)->行区规格:
        '只收行表、解析、切换和配置。解析缺了就抛，行表缺席为空'
        if type(属性) is not dict:
            raise TypeError('行区份额必须是 dict')
        行表=属性.get('rows')
        if 行表 is None:
            行表=()
        if type(行表) not in (list,tuple):
            raise TypeError('行区的 rows 必须是 list 或 tuple')
        if 'resolveText' not in 属性:
            raise ValueError('行区份额缺少 resolveText')
        return 类(
            行表=tuple(行表),
            解析文本=属性['resolveText'],
            切换=属性.get('toggle'),
            配置=属性.get('configure'),
        )


class 行区(组件):
    '按声明顺序列出组件。超过十行出现筛选'

    def __init__(自身,属性:dict):
        '筛选词与失败过的画稿留在实例上'
        super().__init__(属性)
        自身.规格=行区规格.从份额(自身.属性)
        自身.筛选=''
        自身.画稿失败={}

    def 渲染(自身)->元素:
        '根就是详情页里的一个分区'
        自身.规格=行区规格.从份额(自身.属性)
        行表=自身.规格.行表
        显示=自身.可见行(行表)
        头子=[h4({'data-dsh-css':样式模块,'class':'sectionTitle'},'包含的组件')]
        if len(行表)>0:
            头子.append(span({'data-dsh-css':样式模块,'class':'sectionCount'},自身.计数句(行表)))
        子=[div({'data-dsh-css':样式模块,'class':'sectionHead'},*头子)]
        if len(行表)==0:
            子.append(行区状态句('这个插件包不包含任何组件。'))
        if len(行表)>行筛选阈值:
            子.append(自身.取筛选框())
        if len(行表)>0 and len(显示)==0:
            子.append(行区状态句('没有匹配的组件。'))
        if len(显示)>0:
            行列=[]
            for 行,文 in 显示:
                行列.append(自身.计算行(行,文))
            子.append(ul({'data-dsh-css':样式模块,'class':'rows'},*行列))
        return section({
            'class':'detailSection',
            'data-dsh-css':样式模块,
            'data-plugin-rows':'',
        },*子)

    def 计数句(自身,行表:tuple)->str:
        '共几个、几个在跑、几个停用、几个异常'
        异常=0
        关闭=0
        运行=0
        for 行 in 行表:
            if 行.阶段=='failed':
                异常=异常+1
            if 行.启用 is not True:
                关闭=关闭+1
            if 行.启用 is True and 行.阶段=='active':
                运行=运行+1
        句列=[f'共 {len(行表)} 个']
        if 运行>0:
            句列.append(f'{运行} 运行中')
        if 关闭>0:
            句列.append(f'{关闭} 已停用')
        if 异常>0:
            句列.append(f'{异常} 异常')
        return ' · '.join(句列)

    def 取筛选框(自身)->元素:
        '筛选框。值来自实例，输入一次就重组行列表'
        return input({
            'type':'search',
            'class':'partsFilter',
            'data-dsh-css':样式模块,
            'data-rows-filter':'',
            'placeholder':'筛选组件',
            'aria-label':'筛选组件',
            'value':自身.筛选,
            '输入中时':自身.改筛选,
        })

    def 改筛选(自身,事件:object):
        '记下筛选词，重画整个行区'
        自身.筛选=str(事件.target.value)
        自身.刷新()

    def 可见行(自身,行表:tuple)->list:
        '按筛选词挑行。名称、说明、行标识和模块名都参与匹配'
        解析=自身.规格.解析文本
        查询=自身.筛选.strip().lower()
        显示=[]
        for 行 in 行表:
            文=行.展示(解析)
            块=[文.标题,文.说明,行.行标识,行.模块名]
            命中=查询==''
            if 命中 is not True:
                for 项 in 块:
                    if 项 is not None and 查询 in 项.lower():
                        命中=True
                        break
            if 命中:
                显示.append((行,文))
        return 显示

    def 计算行(自身,行节点:行快照,展示:行展示)->元素:
        '一行的图、名称、状态、开关和元信息错误'
        # 标上失败或关闭，并放上这一行的图
        行标识=行节点.行标识
        项额外={'data-plugin-row':行节点.入口标识 if 行节点.入口标识 is not None else 行标识}
        if 行节点.阶段=='failed':
            项额外['data-state']='failed'
        elif 行节点.启用 is not True:
            项额外['data-state']='off'
        图子=[]
        图子.append(包画稿({
            'src':行节点.元.图标 if 行节点.元 is not None else None,
            'row':True,
            '失败源':自身.画稿失败.get(行标识),
            '记失败':自身.记画稿失败(行标识),
        }))
        线子=[span({'data-dsh-css':样式模块,'class':'rowIcon','aria-hidden':'true'},*图子)]
        # 有配置页时名称是打开按钮，否则只显示名和模块
        配置=自身.规格.配置
        有页=配置 is not None and 配置['has'](行节点) is True
        if 有页:
            开子=[
                span({'data-dsh-css':样式模块,'class':'rowId'},展示.标题),
                具名图标.右chevron14({
                    'size':14,
                    'class':'rowOpenIcon',
                    'data-dsh-css':样式模块,
                }),
            ]
            主子=[button({
                'type':'button',
                'class':'rowOpen',
                'data-dsh-css':样式模块,
                'aria-label':f"配置 {展示.标题}",
                '被点击时':自身.行打开(行节点),
            },*开子)]
        else:
            主子=[span({'data-dsh-css':样式模块,'class':'rowId'},展示.标题)]
        if 展示.说明 is not None:
            主子.append(span({'data-dsh-css':样式模块,'class':'rowModule'},展示.说明))
        if 展示.标题!=行标识:
            主子.append(code({'data-dsh-css':样式模块,'class':'rowModule'},行标识))
        if 展示.标题!=行节点.模块名:
            主子.append(code({'data-dsh-css':样式模块,'class':'rowModule'},行节点.模块名))
        # 状态点、开关，元信息出错再挂在行下
        线子.append(div({'data-dsh-css':样式模块,'class':'rowMain'},*主子))
        线子.append(span({'data-dsh-css':样式模块,'class':'rowState'},
            状态点标记(状态=行节点.状态点()),
            行节点.阶段文(),
        ))
        切换=自身.规格.切换
        if 切换 is not None:
            线子.append(自身.计算行开关(行节点,展示,切换))
        项子=[div({'data-dsh-css':样式模块,'class':'rowLine'},*线子)]
        错误码=None if 行节点.元 is None else 行节点.元.错误
        if 错误码 is not None:
            项子.append(元数据错误(错误码))
        return li({'data-dsh-css':样式模块,'class':'row',**项额外},*项子)

    def 计算行开关(自身,行节点:行快照,展示:行展示,切换:dict)->元素:
        '一行的开关。没有活入口或 Host 拒绝时锁上'
        锁=行节点.只读理由
        题文=None if 锁 is None else 管理错误(码=锁).说明()
        return 开关标记(
            选中=行节点.启用,
            禁用=切换['busy'](行节点) is True or 锁 is not None,
            标签=f"启用组件 {展示.标题 or ''}",
            题文=题文,
            变更=自身.行开关变更(行节点),
        )

    def 记画稿失败(自身,行标识:str)->可调用:
        '这一行的图标解码失败，记下来让下一轮画默认稿'
        def 记(地址:str|None):
            '记下失败地址并重画行区'
            自身.画稿失败[行标识]=地址
            自身.刷新()
        return 记

    def 行打开(自身,行节点:行快照)->可调用:
        '打开这一行的配置。回调按行造好，点击时再读当前份额'
        def 点击_配置按钮(_事件:object=None):
            配置=自身.规格.配置
            if 配置 is not None:
                配置['open'](行节点)
        return 点击_配置按钮

    def 行开关变更(自身,行节点:行快照)->可调用:
        '启停这一行。回调按行造好，点击时再读当前份额'
        def 改开关(启用:bool):
            切换=自身.规格.切换
            if 切换 is not None:
                切换['onSetEnabled'](行节点,启用)
        return 改开关
