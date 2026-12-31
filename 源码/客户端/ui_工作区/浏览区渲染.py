'浏览区渲染：头部控件、挑选流与整块界面描述'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,span
lazy from ..ui_基础界面组件 import 输入框
lazy from ..ui_基础界面组件 import 图标按钮
lazy from .浏览区基础 import 视图选项菜单,搜索上限码元
lazy from .选择器 import 工作区挑选流
lazy from .样式_浏览区 import 样式模块
if 仅类型检查:
    from pywebbridge.元素 import 元素
    from .浏览区读规格 import 浏览快照

__all__=[]


class 浏览区渲染:
    '头部控件、挑选流与整块界面描述。所有控件都声明成子组件'

    def 头部声明(自身,快照:浏览快照):
        '搜索钮、输入框、清除钮、视图选项、添加钮与挑选流'
        # 搜索钮和输入，展开时再加清除
        额外={'aria-expanded':'true' if 自身.搜索展开 else 'false'}
        if 快照.搜索快捷 is not None and 快照.搜索快捷.get('aria'):
            额外['aria-keyshortcuts']=str(快照.搜索快捷['aria'])
        yield ('搜钮',图标按钮,{
            'name':'search-16','size':11 if 自身.搜索展开 else 14,
            'class':'searchButton','data-dsh-css':样式模块,
            'aria-label':'搜索会话','onClick':自身.点击_搜索按钮,'extra':额外,
        })
        yield ('搜索输入',输入框,{
            'class':'searchInput','data-dsh-css':样式模块,
            'value':自身.查询,'placeholder':'搜索会话名称',
            'maxLength':搜索上限码元,'aria-label':'搜索会话',
            'onInput':自身.改查询,'onKeyDown':自身.搜索键,
        })
        if 自身.搜索展开:
            yield ('清除钮',图标按钮,{
                'name':'close-16','size':14,'class':'clearButton',
                'data-dsh-css':样式模块,'aria-label':'清除搜索',
                'onClick':自身.点击_清除按钮,
            })
        # 宽屏把动作放进头部，窄屏只留轨道钮
        if 自身.宽:
            yield from 自身.动作声明(快照)
        else:
            yield ('轨钮',图标按钮,{
                'name':'search-16','size':18,'class':'searchButton',
                'data-dsh-css':样式模块,'aria-label':'搜索会话',
                'onClick':自身.点击_轨道,
            })
        if 自身.宽:
            yield from 自身.挑选声明(快照)

    def 动作声明(自身,快照:浏览快照):
        '视图选项与添加钮'
        yield ('视图选项',视图选项菜单,{'存储':自身.属性['存储']})
        加属性={
            'name':'plus-16','size':16,'class':'iconButton',
            'data-dsh-css':样式模块,'aria-label':'添加工作区',
            'onClick':自身.点击_添加按钮,
        }
        if 快照.添加快捷 is not None and 快照.添加快捷.get('aria'):
            加属性['extra']={'aria-keyshortcuts':str(快照.添加快捷['aria'])}
        yield ('添加钮',图标按钮,加属性)

    def 挑选声明(自身,快照:浏览快照):
        '添加工作区的目录流。只在目录流洞有人填时声明'
        if 快照.可添加 is not True:
            return
        属性=自身.属性

        def 画侧栏流(流主:object)->object:
            '侧栏目录流'
            return 属性['renderSlot']('sidebar.workspaces.directoryFlow',流主)

        def 选了工作区(工作区号:object):
            '添加后开一个会话，保留已有草稿'
            属性['closeAddWorkspace']()
            属性['startSession'](工作区号,{'clearPreviousDraft':False})

        yield ('挑选流',工作区挑选流,{
            'open':快照.快捷.添加请求,
            '工作区':属性['工作区'],
            '槽位':属性['槽位'],
            '目录流洞':属性['目录流洞'],
            'createWorkspace':属性['createWorkspace'],
            'renderDirectoryFlow':画侧栏流,
            'addOnly':True,
            'onBusyChange':属性['setDirectoryBusy'],
            'onPick':选了工作区,
            'onClose':属性['closeAddWorkspace'],
        })

    def 计算整块(自身,快照:浏览快照)->元素:
        '标题、搜索、动作与列表。整块就是这一棵'
        # 宽屏才放标题和搜索槽
        头子=[]
        if 自身.宽:
            类列=['sectionLabel','wide']
            if 自身.搜索展开:
                类列.append('sectionLabelHidden')
            头子.append(span({
                'class':' '.join(类列),'data-dsh-css':样式模块,
            },'会话' if 快照.分组=='flat' else '工作区'))
            搜索子=[]
            for 标识 in ('搜钮','搜索输入','清除钮'):
                坑=自身.取坑(标识)
                if 坑 is not None:
                    搜索子.append(坑)
            头子.append(div({
                'class':'searchSlot'+(' searchSlotExpanded' if 自身.搜索展开 else ''),
                'data-dsh-css':样式模块,
            },div({
                'class':'search'+(' searchExpanded' if 自身.搜索展开 else ''),
                'data-dsh-css':样式模块,
                '被点击时':自身.点击_搜索按钮,
            },*搜索子)))
        # 视图、添加和挑选流放进头部动作
        动作子=[]
        for 标识 in ('视图选项','添加钮','挑选流'):
            坑=自身.取坑(标识)
            if 坑 is not None:
                动作子.append(坑)
        头子.append(div({
            'class':'headerActions'+(
                ' headerActionsHidden' if 自身.宽 and 自身.搜索展开 else ''),
            'data-dsh-css':样式模块,
        },*动作子))
        # 窄屏把轨道钮放在头下，列表始终在最后
        列=[div({'class':'sectionHeader','data-dsh-css':样式模块},*头子)]
        if not 自身.宽:
            轨坑=自身.取坑('轨钮')
            if 轨坑 is not None:
                列.append(div({'class':'search','data-dsh-css':样式模块},轨坑))
        列.append(div({
            'class':'listArea','data-dsh-css':样式模块,
        },div({
            'class':'treeBody wide','data-dsh-css':样式模块,
        },自身.列表描述(快照),span({'class':'fade','data-dsh-css':样式模块}))))
        return div({
            'class':'root'+('' if 自身.宽 else ' rail'),
            'data-dsh-css':样式模块,
        },*列)
