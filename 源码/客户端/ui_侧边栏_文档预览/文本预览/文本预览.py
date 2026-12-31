'文本标签正文：路径、查看器、换行、重载，以及读到的内容或失败'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,p,span
lazy from ..文本与代码.行 import 已载页,最后一行
lazy from ..文档.不可预览 import 不可预览二进制路径
lazy from ..文档.注册表 import 匹配文档预览,二进制文档路径,预览表变了
lazy from ..文本与代码.纯文本登记 import 纯文本体标识
lazy from ..状态.存储 import 文本存储变了,文档签状态,文本存储
lazy from ..服务.远程过程调用 import 宿主文件,资源变了
lazy from ..面板.失败行 import 失败行
lazy from ..面板.加载指示器 import 加载描述
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_侧边栏_右侧 import 页签变了,快捷键变了
lazy from ..样式_文本预览 import 样式模块,所有样式
lazy from .文本预览画面 import (
    路径字形,不换行路径,换行路径,路径标签,等待描述,不可预览描述,失败尾,重载提示行,
)
lazy from .文本预览分页 import 文本预览分页

__all__=['文本预览','样式模块','所有样式']


class 文本预览(文本预览分页,组件):
    '右侧文本标签正文：路径、查看器、换行、重载，以及读到的内容或失败'
    __样式表__=所有样式
    __监听事件__=(页签变了,资源变了,文本存储变了,预览表变了,快捷键变了)#其中任一项变了就重算这一轮

    def __init__(自身,属性:dict):
        '只存查看器菜单的开合与上一次交出去的依赖组'
        super().__init__(属性)
        自身.菜单开=False
        自身.上次设资源=None

    def 读快照(自身)->tuple:
        '这一轮要读的全部分支输入'
        属性=自身.属性
        签=属性['页签'].读()['tab']
        元=属性['资源'].取源(签['contentId']).读快照()
        文件=宿主文件(签['contentId'])
        状态=属性['存储'].读快照().按签.get(签['id'])
        定义列表=属性['预览表'].取快照()
        if 定义列表 is None:
            定义列表=[]
        return 签,元,文件,状态,定义列表

    def 挑查看器(自身,定义列表:list,状态:文档签状态|None,文件:dict)->tuple:
        '按已登记实现与不可预览名单挑这一轮的实现'
        不可看=不可预览二进制路径(文件['path'])
        匹配=匹配文档预览(定义列表,文件['path'])
        if len(匹配)>0 and 二进制文档路径(定义列表,文件['path']):
            候选=匹配
        elif len(匹配)==0 and 不可看:
            候选=匹配
        else:
            回落=None
            for 定义 in 定义列表:
                if 定义['id']==纯文本体标识:
                    回落=定义
                    break
            候选=list(匹配) if 回落 is None else list(匹配)+[回落]
        选中=None
        显式=状态.查看器标识 if 状态 is not None else None
        for 项 in 候选:
            if 项['id']==显式:
                选中=项
                break
        if 选中 is None and len(候选)>0:
            选中=候选[0]
        return 候选,选中,不可看

    def 当前视图(自身,状态:文档签状态|None,选中:dict|None)->tuple:
        '已持有的那一份。模式或实现换过时为空'
        模式=选中['loading'] if 选中 is not None else None
        内容渲染器=选中['id'] if 模式=='renderer' and 选中 is not None else None
        状态模式=状态.模式 if 状态 is not None and 状态.模式 is not None else 'text-pages'
        已有渲染器=状态.内容渲染器标识 if 状态 is not None else None
        当前=状态 if 状态 is not None and 状态模式==模式 and 已有渲染器==内容渲染器 else None
        return 模式,当前

    def 渲染(自身)->object:
        '读这一轮快照并画，读取在画完之后发出'
        属性=自身.属性
        签,元,文件,状态,定义列表=自身.读快照()
        候选,选中,不可看=自身.挑查看器(定义列表,状态,文件)
        模式,当前=自身.当前视图(状态,选中)
        根=自身.画这一轮(签,元,文件,状态,当前,选中,候选,模式,不可看)
        自身.发出读取(签,元,文件,状态,模式,选中,当前)
        重载=自身.绑定重载(签,文件,模式,选中)
        if 签.get('actions') is not None and 'bindCommands' in 签['actions']:
            签['actions']['bindCommands']({'refresh':重载})
        return 根

    def 画这一轮(自身,签:dict,元:dict,文件:dict,状态:文档签状态|None,当前:文档签状态|None,选中:dict|None,候选:list,模式:object,不可看:bool)->object:
        '三选一：不可预览、等待、正文'
        属性=自身.属性
        元值=元.get('value')
        绝对=元值.get('absolutePath') if 元值 is not None else None
        if 绝对 is None and 当前 is not None and 当前.完整 is not None:
            绝对=当前.完整.get('absolutePath')
        展示路径=绝对 if isinstance(绝对,str) else 文件['path']
        文件主={'absolutePath':绝对} if isinstance(绝对,str) else None
        画槽=属性['renderSlot']
        if 不可看 and 选中 is None:
            头槽=[画槽('sidebar.right.tab.document.actions',文件主)]
            空槽=[画槽('sidebar.right.tab.document.unpreviewable',文件主)]
            return 不可预览描述(展示路径,文件主,头槽,空槽)
        if 状态 is None or 选中 is None:
            return 等待描述(元,加载描述('文档渲染中...'))
        观察版本=元值.get('version') if 元值 is not None else None
        return 自身.画正文(
            签,元,文件,状态,当前,选中,候选,模式,展示路径,文件主,观察版本,画槽,
        )

    def 画正文(自身,签:dict,元:dict,文件:dict,状态:文档签状态,当前:文档签状态|None,选中:dict,候选:list,模式:object,展示路径:str,文件主:dict|None,观察版本:object,画槽:可调用)->object:
        '有实现时的顶栏和正文'
        #先算已载页、有没有内容、版本变了没，以及导航要去的行
        属性=自身.属性
        已载=已载页(当前.已读页 if 当前 is not None else {})
        到行=最后一行(已载)
        能读=元.get('status')!='none'
        if 模式=='renderer':
            有内容=当前 is not None and 当前.版本 is not None
        else:
            有内容=len(已载)>0 or (当前 is not None and 当前.完整 is not None)
        版本变了=False
        if 当前 is not None and 当前.版本 is not None and 观察版本 is not None:
            版本变了=观察版本!=当前.版本 and 观察版本!=当前.观察版本
        if 状态.资源已变:
            版本变了=True
        在载=当前 is not None and 当前.加载中
        导航=签['navigation']
        参数=导航.get('params')
        行号=参数['line'] if 参数 is not None and 'line' in 参数 else None
        重载=自身.绑定重载(签,文件,模式,选中)

        #元数据失败或文件已更新时，在顶上放一条重载提示
        根子=[]
        元失败=元.get('failure')
        if 元失败 is not None and 有内容:
            根子.append(重载提示行(失败行(元失败),'data-textpreview-meta-failed',重载))
        elif 版本变了:
            根子.append(重载提示行('文件已更新，当前显示为旧内容','data-textpreview-changed',重载))

        #路径和查看器在左，换行与重读由填充头栏补上
        头子=[路径标签(展示路径)]
        头子.extend(自身.计算查看器(签,状态,选中,候选))
        内容=自身.编内容(模式,当前,已载,签)
        自身.填充头栏(头子,签,状态,内容,重载,选中,画槽,文件主)
        根子.append(div({'data-dsh-css':样式模块,'class':'header'},*头子))

        #正文体和导航应答都用这一轮算好的页
        根子.append(自身.计算正文体(
            签,文件,状态,当前,选中,模式,展示路径,文件主,
            已载,有内容,能读,观察版本,内容,在载,画槽,
        ))
        自身.应答导航(签,当前,导航,行号,模式,到行,能读,观察版本,文件)
        return div({
            'data-dsh-css':样式模块,
            'class':'preview',
            'data-textpreview-state':'text',
            'data-textpreview-url':签['contentId'],
            'data-document-preview':选中['id'],
        },*根子)

    def 填充头栏(自身,头子:list,签:dict,状态:文档签状态,内容:dict|None,重载:可调用,选中:dict,画槽:可调用,文件主:dict|None):
        '头栏右半：换行、内容动作、自动刷新、重读与交给宿主的动作'
        if 选中.get('wrap'):
            头子.append(自身.计算换行钮(签,状态))
        if 内容 is not None:
            头子.append(画槽(
                'sidebar.right.tab.document.action',
                {'content':内容,'页签':自身.属性['页签']},
                {'entryKey':选中['id']},
            ))
        头子.append(自身.计算自动钮(签,状态))
        头子.append(自身.计算重读钮(签,重载))
        if 文件主 is not None:
            头子.append(画槽('sidebar.right.tab.document.actions',文件主))

    def 计算正文体(自身,签:dict,文件:dict,状态:文档签状态,当前:文档签状态|None,选中:dict,模式:object,展示路径:str,文件主:dict|None,已载:list,有内容:bool,能读:bool,观察版本:object,内容:dict|None,在载:bool,画槽:可调用)->object:
        '正文体：等待、内容槽、失败与加载更多'
        体属性={
            'data-dsh-css':样式模块,
            'class':'body wrap' if 状态.换行 else 'body',
            'data-textpreview-body':'',
        }
        if 状态.换行:
            体属性['data-textpreview-wrap']=''
        体子=[]
        if 模式!='renderer' and not 有内容 and (当前 is None or 当前.失败 is None):
            体子.append(加载描述('文档渲染中...'))
        if 内容 is not None:
            回退=p({'data-dsh-css':样式模块,'class':'statusLine'},
                f'预览器 {选中["title"]()} 不可用')
            体子.append(画槽(
                'sidebar.right.tab.document',
                {
                    'resourceAddress':签['contentId'],
                    'content':内容,
                    'wrap':状态.换行,
                    'addResource':自身.绑定加地址(签),
                    'setResources':自身.绑定设地址(签),
                    '页签':自身.属性['页签'],
                },
                {'entryKey':选中['id'],'fallback':回退},
            ))
        体子.extend(自身.计算失败尾(签,文件,当前,有内容,展示路径,文件主,能读,观察版本,已载))
        体子.extend(自身.计算更多(签,文件,当前,模式,已载,能读,观察版本,在载))
        return div(体属性,*体子)

    def 应答导航(自身,签:dict,当前:文档签状态|None,导航:dict,行号:object,模式:object,到行:int,能读:bool,观察版本:object,文件:dict):
        '还没应答的导航：够不着就继续读，够着就把应答记下'
        if 当前 is None:
            return None
        修订=导航.get('revision')
        存储=自身.属性['存储']
        if 当前.导航修订==修订:
            return None
        if 行号 is None or 模式!='text-pages':
            存储.已导航(签['id'],修订)
            return None
        if 行号>到行 and not 当前.到尾:
            if not 当前.加载中 and 当前.失败 is None and 能读:
                自身.读下一页(能读,当前,文件,签,到行,观察版本)
            return None
        存储.已导航(签['id'],修订)
        return None

    def 计算查看器(自身,签:dict,状态:文档签状态,选中:dict,候选:list)->list:
        '两个以上实现才有查看器切换。菜单项都在这一棵描述里'
        #只有一个实现时不给切换
        if len(候选)<=1:
            return []
        存储=自身.属性['存储']

        def 切换(事件:object=None):
            '打开或关上查看器菜单'
            自身.菜单开=not 自身.菜单开
            自身.刷新()

        钮=button({
            'data-dsh-css':样式模块,
            'class':'tool viewerTool',
            'type':'button',
            'aria-label':'打开方式',
            'title':选中['title'](),
            'aria-expanded':'true' if 自身.菜单开 else 'false',
            'data-document-viewer-menu':'',
            '被点击时':切换,
        },选中['title']())

        #菜单关上只留按钮；打开时把每个实现收进同一棵菜单
        if 自身.菜单开 is not True:
            return [钮]
        行=[]
        for 项 in 候选:
            行.append(button({
                'type':'button',
                'class':'zoomMenuItem',
                'data-dsh-css':样式模块,
                'aria-pressed':'true' if 项['id']==选中['id'] else 'false',
                '被点击时':自身.绑定查看器(存储,签,项['id']),
            },项['title']()))
        return [钮,div({'class':'zoomMenu','data-dsh-css':样式模块,'role':'menu'},*行)]

    def 绑定查看器(自身,存储:文本存储,签:dict,标识:object)->可调用:
        '查看器每一项的回调'
        def 点(事件:object=None):
            '记下显式查看器并关上菜单'
            存储.已选(签['id'],标识)
            自身.菜单开=False
            自身.刷新()

        return 点

    def 计算换行钮(自身,签:dict,状态:文档签状态)->object:
        '自动换行开关'
        换行开=状态.换行
        存储=自身.属性['存储']

        def 点击(事件:object=None):
            '切换换行'
            存储.已切换换行(签['id'])

        return button({
            'data-dsh-css':样式模块,
            'class':'tool',
            'type':'button',
            'aria-pressed':'true' if 换行开 else 'false',
            'aria-label':'自动换行',
            'data-textpreview-tool':'wrap',
            '被点击时':点击,
        },路径字形(不换行路径 if 换行开 else 换行路径))

    def 计算自动钮(自身,签:dict,状态:文档签状态)->object:
        '自动刷新开关'
        自动开=状态.自动刷新
        存储=自身.属性['存储']

        def 点击(事件:object=None):
            '切换自动刷新'
            存储.切换自动刷新(签['id'])

        return span({'hidden':True},button({
            'data-dsh-css':样式模块,
            'class':'tool',
            'type':'button',
            'aria-label':'自动刷新',
            'aria-pressed':'true' if 自动开 else 'false',
            'data-textpreview-tool':'auto-refresh',
            '被点击时':点击,
        },(具名图标.暂停16 if 自动开 else 具名图标.播放16)({})))

    def 计算重读钮(自身,签:dict,重载:可调用)->object:
        '工具栏上的重读'
        快捷=签.get('refreshShortcut')
        属性={
            'data-dsh-css':样式模块,
            'class':'tool',
            'type':'button',
            'aria-label':'重新读取文件',
            'data-textpreview-tool':'reload',
            '被点击时':重载,
        }
        if 快捷 is not None and 'aria' in 快捷:
            属性['aria-keyshortcuts']=快捷['aria']
        return button(属性,具名图标.刷新16({}))

    def 计算失败尾(自身,签:dict,文件:dict,当前:文档签状态|None,有内容:bool,展示路径:str,文件主:dict|None,能读:bool,观察版本:object,已载:list)->list:
        '失败时的尾块'
        if 当前 is None or 当前.失败 is None:
            return []
        到行=最后一行(已载)

        def 重试(事件:object=None):
            '失败后接着读下一页'
            自身.读下一页(能读,当前,文件,签,到行,观察版本)

        槽节点=[]
        if 文件主 is not None:
            槽节点.append(自身.属性['renderSlot']('sidebar.right.tab.document.unpreviewable',文件主))
        return [失败尾(当前.失败,有内容,展示路径,文件主,重试,槽节点)]

    def 计算更多(自身,签:dict,文件:dict,当前:文档签状态|None,模式:object,已载:list,能读:bool,观察版本:object,在载:bool)->list:
        '文本模式下的加载更多'
        if 模式!='text-pages' or 当前 is None or len(已载)==0 or 当前.到尾 or 当前.失败 is not None:
            return []
        到行=最后一行(已载)

        def 点击(事件:object=None):
            '加载下一页'
            自身.读下一页(能读,当前,文件,签,到行,观察版本)

        更多属性={
            'data-dsh-css':样式模块,
            'class':'more',
            'type':'button',
            'data-textpreview-more':'',
            '被点击时':点击,
        }
        if 在载:
            更多属性['disabled']=True
            return [button(更多属性,'加载中…')]
        return [button(更多属性,'加载更多')]

    def 发出读取(自身,签:dict,元:dict,文件:dict,状态:文档签状态|None,模式:object,选中:dict|None,当前:文档签状态|None):
        '画完之后发出这一轮要做的读取。依赖组、首次进入与自动重读都在这里'
        属性=自身.属性
        元值=元.get('value')
        观察版本=元值.get('version') if 元值 is not None else None
        能读=元.get('status')!='none'
        设键=(签['id'],选中['id'] if 选中 is not None else None,签['contentId'])
        if 设键!=自身.上次设资源:
            自身.上次设资源=设键
            属性['setResources'](签['id'],[签['contentId']])
        if 当前 is None:
            if not 能读 or 模式 is None or 选中 is None:
                return
            if 模式=='text-pages':
                属性['loadPage'](签['id'],文件,1,观察版本)
            elif 模式=='bytes-complete':
                属性['loadAll'](签['id'],文件,观察版本)
            else:
                属性['prepareRenderer'](签['id'],选中['id'],观察版本)
            return
        if 状态 is None:
            return
        版本变了=False
        if 当前.版本 is not None and 观察版本 is not None:
            版本变了=观察版本!=当前.版本 and 观察版本!=当前.观察版本
        if 状态.资源已变:
            版本变了=True
        if 状态.自动刷新 and 版本变了 and 当前.加载中 is not True and 元.get('status')=='live':
            自身.重载(签,文件,模式,选中,观察版本)

    def 重载(自身,签:dict,文件:dict,模式:object,选中:dict|None,观察版本:object):
        '按当前模式重读'
        属性=自身.属性
        元值=属性['资源'].取源(签['contentId']).读快照().get('value')
        版本=观察版本
        if 元值 is not None and 元值.get('version') is not None:
            版本=元值['version']
        if 模式=='text-pages':
            属性['reloadPages'](签['id'],文件,版本)
        elif 模式=='bytes-complete':
            属性['reloadAll'](签['id'],文件,版本)
        elif 选中 is not None:
            属性['prepareRenderer'](签['id'],选中['id'],版本,True)

    def 绑定重载(自身,签:dict,文件:dict,模式:object,选中:dict|None)->可调用:
        '把这一轮的重载收成无参回调'
        属性=自身.属性
        元值=属性['资源'].取源(签['contentId']).读快照().get('value')
        观察版本=元值.get('version') if 元值 is not None else None

        def 重载():
            '按钮与快捷键共用的重读'
            自身.重载(签,文件,模式,选中,观察版本)

        return 重载

    def 绑定加地址(自身,签:dict)->可调用:
        '观察渲染器新读到的文件'
        def 加地址(地址:str):
            '把新依赖交给资源服务'
            自身.属性['addResource'](签['id'],地址)

        return 加地址

    def 绑定设地址(自身,签:dict)->可调用:
        '换成渲染器这一轮的依赖，并带上文档自己'
        def 设地址(地址列表:list):
            '整份依赖替换'
            自身.属性['setResources'](签['id'],[签['contentId']]+list(地址列表))

        return 设地址
